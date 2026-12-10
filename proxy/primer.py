"""Primer: a mitmproxy addon that replaces Japanese text in the game server's responses.

    mitmdump -s proxy/primer.py --set primer_volumes=<dir>

Only responses are changed, and only text: numbers are never touched (the client sends its stats
back for the server to compare; see docs/FEASIBILITY.md). Requests pass through unchanged.

A volume is a JSON file in the volumes directory: {"kind": "<kind>", "entries": {"<id>": "<English>"}}.
Kinds so far:
  dungeon   dungeon names by dungeon id   (/dff/world/dungeons: dungeons[].name)
  phrase    exact Japanese string -> English, applied to every string value in every API response
            (whole values only: never keys, never partial matches, never numbers)
  ui_id     interface string id -> English (overrides "ui"; short forms for tight buttons)
  effect    Japanese name -> English effect line; replaces the description of any object with that name
  ui        interface strings: exact Japanese text -> English, applied to the shell page's
            text-master table (the client's interface string table)
  template  exact Japanese text of template text nodes -> English, swapped in the page as it renders
            (a script injected into the shell page)
  dom       like template, for text nodes of HTML that arrives inside API strings (boss info
            tables, event pages); merged into the same in-page swap table
"""
from __future__ import annotations

import html as html_mod
import json
import os
import re
import subprocess
import threading

from mitmproxy import ctx, http

HOST = "dff.sp.mbga.jp"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the Primer checkout
# the battle page and every battle endpoint (begin/init/win/lose/escape, event variants included)
BATTLE_RX = re.compile(r"^/dff/battle/|/(get_battle_init_data|begin_battle\w*|win_battle|lose_battle|escape_battle|quit_battle|battle_win|battle_lose)$|/battle/(win|lose|escape|begin_session|begin_battle)")
# Experimental battle text (primer_battle_text): wraps kickmotor.nativefn.call, the one bridge the battle
# scripts use to drive the native renderer, and swaps the text of "setText" commands for English from
# /__primer_battle_dict just before they're drawn. Commands may arrive as objects or JSON strings.
BATTLE_HOOK = (
    "<script>(function(){var D=null,J=/[\\u3040-\\u30ff\\u3400-\\u9fff]/;"
    "function dict(){if(D)return D;try{var x=new XMLHttpRequest();x.open('GET','/__primer_battle_dict',false);x.send();"
    "D=JSON.parse(x.responseText||'{}');}catch(_){D={};}return D;}"
    # strings not in the battle's dict (rewards, result labels...) are asked of the proxy once each
    # a miss is retried after 3 s (the battle's data may not have reached the proxy yet)
    "var Q={},M={};function ask(t){if(t in Q)return Q[t];if(M[t]&&Date.now()-M[t]<3000)return null;var e=null;try{var x=new XMLHttpRequest();"
    "x.open('GET','/__primer_battle_dict?t='+encodeURIComponent(t),false);x.send();e=JSON.parse(x.responseText||'{}').t;}catch(_){}"
    "if(typeof e==='string'){Q[t]=e;return e;}M[t]=Date.now();return null;}"
    # every Japanese setText the hook sees is noted once (locally), to tell layout text from script text
    "var SEEN={};function note(t){if(SEEN[t])return;SEEN[t]=1;try{var x=new XMLHttpRequest();x.open('POST','/__primer_debug',true);"
    "x.send(JSON.stringify({battle_settext:t}));}catch(_){}}"
    "function en(t){if(typeof t!=='string'||!J.test(t))return null;var d=dict(),e=d[t];if(e===undefined)e=d[t.trim()];"
    "if(typeof e==='string')return e;return ask(t);}"
    "function fixc(c){if(c&&c.exec==='setText'){var e=en(c.text);if(e!==null)c.text=e;else if(typeof c.text==='string'&&J.test(c.text))note(c.text);}}"
    # fixed labels of the result screens live in the layout files (S__ nodes), which load from the device
    # cache and are never set by the scripts: when the result layer is created, and when a character's EXP
    # or crystal row is copied from its template (createNode exp_chara_nul -> dup_exp_N), queue setText commands for
    # them. Display only, after the win was sent (the result shows the server's answer).
    "var RL={title_txt:'Battle Results',S__exp_get_key_txt:'EXP',S__exp_get_key_txt_01:'EXP',S__exp_num_key_txt:'EXP',"
    "S__gil_key_txt:'Gil',S__reward_battle_title_txt:'Rewards',S__text_reward_anima_lens_title:'Anima Lens Rewards',"
    "S__text_reward_clear_title:'Clear Rewards',S__text_reward_master_title:'Mastery Rewards',S__text_reward_first_title:'First-Clear Rewards',"
    "S__text_next_btn:'Next',special_score_txt:'Special Score',S__countdown_txt:'Clear Time'},"
    "RA={S__magia_lv_title_txt:'Magia Lv',S__magia_unused_point_title_txt:'Magia Points',S__exp_lv_next_title_txt:'Next Lv',"
    "S__magia_exp_to_next_lv_txt:'Next Lv'},RT={S__talisman_exp_lv_next_title_txt:'Next Lv'},P=[];"
    "function st(c){if(!c)return;var m=null,t=null;if(c.exec==='createLayer'&&c.layer==='layer_battle_result')m=RL;"
    "else if(c.exec==='createNode'&&c.layer==='layer_battle_result_assets'&&(c.node==='exp_chara_nul'||c.node==='talisman_exp_chara_nul')){m=c.node==='exp_chara_nul'?RA:RT;t=c.name;}"
    "if(!m)return;for(var k in m){var x={exec:'setText',layer:c.layer,node:k,text:m[k]};if(t)x.topNode=t;P.push(x);}}"
    "function fix(a){if(!a)return a;if(typeof a==='string'){if(a.indexOf('setText')<0&&a.indexOf('createLayer')<0&&a.indexOf('exp_chara_nul')<0)return a;"
    "try{var o=JSON.parse(a);fix(o);return JSON.stringify(o);}catch(_){return a;}}"
    "if(Array.isArray(a)){var n0=a.length;for(var i=0;i<n0;i++){if(typeof a[i]==='string')a[i]=fix(a[i]);else if(Array.isArray(a[i]))fix(a[i]);else{fixc(a[i]);st(a[i]);}}"
    "while(P.length)a.push(P.shift());}else{fixc(a);st(a);}return a;}"
    # the battle scripts call kickmotor.animation.processAnimation(stream) (a JS wrapper over the native
    # bridge); wrap that, and the bridge call itself in case a script goes straight to it
    "function hook(){var k=window.kickmotor,ok=false;if(!k)return false;"
    "var a=k.animation;if(a&&typeof a.processAnimation==='function'){if(!a.__pr){var p=a.processAnimation;"
    "a.processAnimation=function(s){try{fix(s);}catch(_){}return p.apply(this,arguments);};a.__pr=1;}ok=true;}"
    "var f=k.nativefn;if(f&&typeof f.call==='function'&&!f.__pr){try{var o=f.call;f.call=function(n,x){if(n==='processAnimation'){try{arguments[1]=fix(x);}catch(_){}}"
    "return o.apply(this,arguments);};f.__pr=1;}catch(_){}}return ok;}"
    # the game can set up (or replace) kickmotor.animation after this runs, dropping the wrapper: hook
    # early, then keep checking for the whole battle and re-wrap whenever it's gone
    "hook();var n=0,iv=setInterval(function(){hook();if(++n>80){clearInterval(iv);setInterval(hook,500);}},25);"
    # panels the battle page draws as HTML (soul break / ability details, menus): same dict and lookups,
    # applied to visible text nodes only
    "function tn(x){var s=x.nodeValue;if(!s||!J.test(s))return;var k=s.trim(),e=en(k);if(e!==null&&e!==k)x.nodeValue=s.replace(k,e);}"
    "function walk(r){if(!r)return;if(r.nodeType===3){tn(r);return;}if(r.nodeType!==1||r.tagName==='SCRIPT'||r.tagName==='STYLE')return;"
    "var w=document.createTreeWalker(r,NodeFilter.SHOW_TEXT,null,false),x;while((x=w.nextNode()))tn(x);}"
    "function dom(){if(!document.documentElement)return setTimeout(dom,50);walk(document.body||document.documentElement);"
    "new MutationObserver(function(ms){for(var i=0;i<ms.length;i++){var m=ms[i];if(m.type==='characterData')tn(m.target);"
    "else for(var j=0;j<m.addedNodes.length;j++)walk(m.addedNodes[j]);}}).observe(document.documentElement,{childList:true,subtree:true,characterData:true});}"
    "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',dom);else dom();"
    "})();</script>"
)
try:
    VERSION = open(os.path.join(REPO, "VERSION"), encoding="utf-8").read().strip()
except OSError:
    VERSION = "unknown"
# Party labels (Label settings, party set lists): 16 picture labels from a sprite sheet, all with the same
# hidden placeholder text. Drawn over with English names by CSS alone, so nothing the page holds or sends
# changes. (name, text colour) per label type; 13-15 are guesses for post-GL content except Dreambreaker.
# Soft tints (each label keeps its picture's hue, toned down) with a thin dark outline for readability.
PARTY_LABELS = [
    ("No label", "#f2ede4"), ("Series", "#cfcaf2"), ("Element", "#bfe6b4"), ("Power Up", "#b9e3dc"),
    ("Training", "#efc1d4"), ("Full Throttle", "#f0d2a4"), ("Magicite", "#c4d0ee"), ("Abyss", "#b6e0e4"),
    ("Nightmare", "#d6c6ee"), ("Favorites", "#efc6e2"), ("Other", "#c2d6ee"), ("Fragment", "#b9e3d6"),
    ("Dreambreaker", "#c4d0ee"), ("Dreamless", "#efc5cb"), ("Dragon King", "#eeb4b0"), ("Labyrinth", "#d9c8ee"),
    ("Job", "#c6e8b6"), ("Crystal", "#bcd8ee"), ("Gigas", "#e6e0d4"), ("Chaos", "#ddd0ee"),
]
LABEL_CSS = "".join(
    f".img-rep.p-text-label-{i}{{background-image:none!important;width:auto!important;min-width:46px;"
    f"text-indent:0!important;font-size:0!important;overflow:visible!important;text-align:center}}"
    f".img-rep.p-text-label-{i}::before{{content:\"{name}\";font-size:11px;font-weight:600;line-height:17px;"
    f"color:{col};white-space:nowrap;letter-spacing:0.2px;"
    f"text-shadow:0 1px 1px rgba(0,0,0,.85),0 0 1px rgba(0,0,0,.9)}}"
    for i, (name, col) in enumerate(PARTY_LABELS, 1))
# Other text-only pictures that carry no hidden text (so the page script has nothing to swap): drawn over
# by CSS in the places they appear. (selector, English, colour)
PICTURE_LABELS = [
    (".p-text-have.c-anima-lens-panel-title", "Owned", "#fff6de"),
    (".p-text-have.s-coin-panel-title", "Owned", "#fff6de"),
    (".c-memory-lab-prize-cell__required-text.p-text-price", "Cost", "#fff6de"),
    # Change abilities: the Attack / Defend command labels (bigger than the page script's small-label limit)
    (".s-text-ability-attack.img-rep", "Attack", "#ffffff"),
    (".s-text-ability-defense.img-rep", "Defend", "#ffffff"),
]
LABEL_CSS += "".join(
    f"{sel}{{background-image:none!important;text-indent:0!important;overflow:visible!important}}"
    f"{sel}::before{{content:\"{txt}\";display:block;font-size:10px;font-weight:bold;line-height:1.2;color:{col};"
    f"white-space:nowrap;text-shadow:0 0 2px #000,0 0 2px #000}}"
    for sel, txt, col in PICTURE_LABELS)
TEXT_SWAP = (
    # Image labels (.img-rep) hide their DOM text behind a Japanese sprite; once translated,
    # tag the element so the sprite is dropped and the English text shows instead.
    "<style>.img-rep.pr-t{background-image:none!important;color:#fff!important;text-indent:0!important;"
    "overflow:visible!important;font-weight:bold;font-size:10px;letter-spacing:0;"
    "text-shadow:0 0 2px #000,0 0 2px #000,0 0 1px #000}"
    # the game wraps text with word-break:break-all (fine for Japanese, which breaks anywhere anyway);
    # English must wrap between words ("Rec|ord Keeper" otherwise), splitting only an over-long word
    # (the :not(#id) pair gives the rule ID-level specificity, so the game's own !important rules on
    # classes or IDs, as in the Notices body, can't outrank it)
    "html:not(#_pr1):not(#_pr2) body,html:not(#_pr1):not(#_pr2) body *{word-break:normal!important;"
    "overflow-wrap:break-word!important;line-break:auto!important}" + LABEL_CSS + "</style>"
    "<script>(function(){var T=__DICT__;"
    # only small text-only sprites: big ones are buttons whose art is part of the image
    # (the sprite may sit on the parent: <div class="p-text-x img-rep"><p class="img-rep">text</p></div>)
    "function img(p,t){if(!p||!p.classList||!p.classList.contains('img-rep'))return;var q=p.parentNode,els=[p];"
    "if(q&&q.classList&&q.classList.contains('img-rep'))els.push(q);"
    "if(!els.some(function(e){return /(^| )p-text-/.test(e.className);}))return;var h=els[els.length-1].clientHeight;"
    # hidden when drawn (menus built before they open): wait until it gets a size, however long that takes
    "if(!h){if(window.ResizeObserver){if(p.__prw)return;p.__prw=1;var ro=new ResizeObserver(function(){"
    "if(els[els.length-1].clientHeight){ro.disconnect();p.__prw=0;img(p);}});ro.observe(els[els.length-1]);}"
    "else if((t||0)<240)setTimeout(function(){img(p,(t||0)+1);},500);return;}"
    "if(h>32)return;els.forEach(function(e){e.classList.add('pr-t');});"
    "p.style.fontSize=Math.max(8,Math.min(15,Math.round(h*0.8)))+'px';p.style.lineHeight=h+'px';}"
    # dates the templates format themselves: 2026年12月03日(木) 20:00 -> 12/3/2026 (Thu) 20:00
    "var DT=/^(\\d{4})\\u5e74(\\d{1,2})\\u6708(\\d{1,2})\\u65e5\\s*(?:[(\\uff08]([\\u6708\\u706b\\u6c34\\u6728\\u91d1\\u571f\\u65e5])[)\\uff09])?\\s*(\\d{1,2}:\\d{2})?$/,"
    "W={'\\u6708':'Mon','\\u706b':'Tue','\\u6c34':'Wed','\\u6728':'Thu','\\u91d1':'Fri','\\u571f':'Sat','\\u65e5':'Sun'};"
    "function dt(k){var d=DT.exec(k);if(d)return (+d[2])+'/'+(+d[3])+'/'+d[1]+(d[4]?' ('+W[d[4]]+')':'')+(d[5]?' '+d[5]:'');"
    # "<hero>専用": the page glues an (already English) hero name onto 専用 ("only")
    "var o=/^([^\\u3040-\\u30ff\\u3400-\\u9fff]+)\\u5c02\\u7528$/.exec(k);return o?o[1]+' only':undefined;}"
    # English is wider than Japanese: if a translated label overflows its element or one of the
    # two boxes around it (fixed-size buttons), shrink its font step by step, down to 60%
    "function over(e){return e&&e.clientWidth&&(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+2);}"
    "function fit(t,n){if(!t||t.nodeType!==1)return;var b=[t,t.parentElement,t.parentElement&&t.parentElement.parentElement];"
    "if(!t.clientWidth&&!t.offsetParent){if((n||0)<12)setTimeout(function(){fit(t,(n||0)+1);},250);return;}"
    "var fs=parseFloat(getComputedStyle(t).fontSize),min=fs*0.6;"
    "while(fs>min&&b.some(function(e){return over(e)&&getComputedStyle(e).overflow!=='visible'||e===t&&over(e);})){fs-=1;t.style.fontSize=fs+'px';}"
    "}"
    # layout report (opt-in via --set primer_debug=Label1,Label2): for a translated label, send the
    # box chain around it to /__primer_debug, which the proxy answers itself and logs locally
    "var D=__DEBUG__;function dbg(n,e){if(D.indexOf(e)<0)return;setTimeout(function(){try{"
    "var r=document.createRange();r.selectNodeContents(n);var tb=r.getBoundingClientRect(),out={text:e,textBox:[tb.left,tb.right,tb.width],chain:[]},el=n.parentElement;"
    "for(var i=0;i<6&&el;i++,el=el.parentElement){var s=getComputedStyle(el),b=el.getBoundingClientRect();"
    "out.chain.push({tag:el.tagName,cls:el.className,box:[b.left,b.right,b.width],align:s.textAlign,disp:s.display,pos:s.position,"
    "pad:[s.paddingLeft,s.paddingRight],indent:s.textIndent,just:s.justifyContent,bg:(s.backgroundImage||'').slice(0,80),style:el.getAttribute('style')});}"
    "var x=new XMLHttpRequest();x.open('POST','/__primer_debug');x.send(JSON.stringify(out));}catch(_){}},1500);}"
    "function tr(n){var s=n.nodeValue;if(!s)return;var k=s.trim();if(!k)return;var e=T[k];if(e===undefined)e=dt(k);"
    "if(e!==undefined&&e!==k){n.nodeValue=s.replace(k,e);img(n.parentNode);fit(n.parentNode);dbg(n,e);}}"
    "function walk(r){var w=document.createTreeWalker(r,NodeFilter.SHOW_TEXT,null,false),n;while((n=w.nextNode()))tr(n);}"
    "var mo=new MutationObserver(function(ms){for(var i=0;i<ms.length;i++){var m=ms[i];"
    "if(m.type==='characterData'){tr(m.target);continue;}if(m.type==='attributes'){im(m.target);continue;}"
    "for(var j=0;j<m.addedNodes.length;j++){var a=m.addedNodes[j];if(a.nodeType===3)tr(a);else if(a.nodeType===1){walk(a);ims(a);}}}});"
    # game images with English copies (tutorial cards, event pictures): any /dff/static/lang/image/<path>.png,
    # plain or %2F-encoded, is pointed at the proxy's English copy when one exists
    "var IS={};(__IMGS__).forEach(function(p){IS[p]=1;});var IR=/lang(?:\\/|%2F)image(?:\\/|%2F)((?:[A-Za-z0-9_.-]+(?:\\/|%2F))*[A-Za-z0-9_.-]+\\.png)/i,seen={};"
    "function eng(u){var m=IR.exec(u||'');if(!m)return null;var p=m[1].replace(/%2F/gi,'/');"
    "if(D.length&&!seen[u]){seen[u]=1;try{var x=new XMLHttpRequest();x.open('POST','/__primer_debug');x.send(JSON.stringify({image:u,english:!!IS[p]}));}catch(_){}}"
    # hero name pictures are drawn by the proxy on request; unknown heroes bounce back to the original (?o=)
    "if(!IS[p]&&/^buddy\\/\\d+\\/name\\.png$/.test(p))return '/__primer_img/'+p+'?o='+encodeURIComponent(u);"
    "return IS[p]?'/__primer_img/'+p:null;}"
    "function im(e){if(!e||e.nodeType!==1||!e.getAttribute)return;var s=e.getAttribute('src'),r;if(s&&s.indexOf('/__primer_img/')<0&&(r=eng(s)))e.setAttribute('src',r);"
    "var st=e.getAttribute('style');if(st&&IR.test(st)&&st.indexOf('/__primer_img/')<0){var u=/url\\(['\\\"]?([^'\\\")]+)/.exec(st);if(u&&(r=eng(u[1])))e.style.backgroundImage='url('+r+')';}}"
    "function ims(r){im(r);if(r.querySelectorAll){var l=r.querySelectorAll('img,[style*=\"image\"]');for(var i=0;i<l.length;i++)im(l[i]);}}"
    "function go(){walk(document.documentElement);ims(document.documentElement);mo.observe(document.documentElement,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['src','style']});}"
    "if(document.documentElement)go();else document.addEventListener('DOMContentLoaded',go);})();</script>"
)


PLAYER = "{player}"  # in volumes: the player character, named after the account (デシ in the Japanese text)
PLAYER_DEFAULT = "Tyro"  # until the account name has been seen

# Text still in Japanese after translation is noted locally (local/seen/text.jsonl) so it can be
# translated later: some of it (story scenes, first clears, tutorials) is only ever shown once.
# Other players and the account itself must never end up in it: subtrees under these keys are skipped,
# and the account's own name becomes {player}. tools/share_text.py checks again before anything is shared.
# (checked against the captured traffic: fellows, supporters and profiles carry other players' nicknames
# and messages; party_memory_collection/party_name holds names the player typed)
PRIVATE_KEYS = re.compile(r"(?i)friend|fellow|follow|support|guild|profile|nick|(?<!list_)comment|invit|chat|mail|"
                          r"party_set|party_name|party_memory|deck|room|team|ranking|user_name|account|device|token|"
                          r"session|email")
SEEN_MAX = 4000  # longest string noted (Help pages run long; whole data dumps don't)


class Primer:
    def __init__(self):
        self.tables: dict[str, dict[str, str]] = {}
        self.stats: dict[str, int] = {}
        self.player = None

    # The account name arrives as user.name on most API responses. It is kept in memory and cached in
    # mitmproxy's config folder (never in the volumes), so the shell page served at app start has it.
    def player_cache(self) -> str | None:
        try:
            return os.path.join(os.path.expanduser(ctx.options.confdir), "primer_player.txt")
        except Exception:
            return None

    def player_name(self) -> str:
        if self.player is None:
            self.player = ""
            f = self.player_cache()
            try:
                if f and os.path.exists(f):
                    self.player = open(f, encoding="utf-8").read().strip()[:40]
            except OSError:
                pass
        return self.player or PLAYER_DEFAULT

    def see_player(self, j):
        u = j.get("user") if isinstance(j, dict) else None
        name = u.get("name") if isinstance(u, dict) else None
        if not isinstance(name, str) or not name.strip() or name.strip() == self.player_name():
            return
        self.player = name.strip()[:40]
        f = self.player_cache()
        try:
            if f:
                open(f, "w", encoding="utf-8").write(self.player)
                # every account name ever seen, so personal-data checks still cover the main
                # account after switching to a second one
                seen = os.path.join(os.path.dirname(f), "primer_players_seen.txt")
                old = open(seen, encoding="utf-8").read().splitlines() if os.path.exists(seen) else []
                if self.player not in old:
                    open(seen, "a", encoding="utf-8").write(self.player + "\n")
        except OSError:
            pass

    def named(self, s: str) -> str:
        return s.replace(PLAYER, self.player_name()) if PLAYER in s else s

    def load(self, loader):
        # defaults: this repository's volumes/ and the cards built locally by cards/build_cards.py
        loader.add_option("primer_volumes", str, os.path.join(REPO, "volumes"), "directory of translation volumes")
        loader.add_option("primer_update_check", bool, True, "on start, check the Primer git repository for newer translations (notify only)")
        loader.add_option("primer_debug", str, "", "comma-separated English labels whose page layout is reported to primer_debug.jsonl")
        loader.add_option("primer_battle_text", bool, True,
                          "show battle text in English by hooking the battle page's draw calls (set false to turn off); "
                          "battle data itself is never changed")
        loader.add_option("primer_images", str, os.path.join(REPO, "local", "images"),
                          "directory of English replacement images (func_tutorial/<key>/pic_<n>.png)")
        loader.add_option("primer_seen", str, os.path.join(REPO, "local", "seen"),
                          "directory where text still in Japanese is noted (text.jsonl), for tools/share_text.py; "
                          "empty to turn off")

    # --- text still in Japanese, noted for later translation (see PRIVATE_KEYS) ---

    def _seen_file(self) -> str | None:
        d = ctx.options.primer_seen
        return os.path.join(d, "text.jsonl") if d else None

    def seen_keys(self) -> set:
        if not hasattr(self, "_seen"):
            self._seen = set()
            f = self._seen_file()
            try:
                for line in open(f, encoding="utf-8") if f and os.path.exists(f) else []:
                    try:
                        r = json.loads(line)
                        self._seen.add((r["ep"], r["ja"]))
                    except (ValueError, KeyError, TypeError):
                        pass
            except OSError:
                pass
        return self._seen

    def account_names(self) -> list[str]:
        names = {self.player_name()} if self.player else set()
        try:
            f = os.path.join(os.path.expanduser(ctx.options.confdir), "primer_players_seen.txt")
            if os.path.exists(f):
                names.update(n.strip() for n in open(f, encoding="utf-8").read().splitlines() if n.strip())
        except (OSError, AttributeError):
            pass
        return sorted((n for n in names if n and n != PLAYER_DEFAULT), key=len, reverse=True)

    def note_untranslated(self, ep: str, items):
        """Append (key path, string) pairs that are still Japanese to local/seen/text.jsonl, once each."""
        f = self._seen_file()
        if not f:
            return
        ep = re.sub(r"\d{3,}", "N", ep)
        seen, names, out = self.seen_keys(), self.account_names(), []
        today = __import__("datetime").date.today().isoformat()
        for key, s in items:
            s = s.strip()
            if not s or len(s) > SEEN_MAX or not self.JP.search(s):
                continue
            for n in names:
                s = s.replace(n, PLAYER)
            if s == PLAYER or (ep, s) in seen:
                continue
            seen.add((ep, s))
            out.append(json.dumps({"ep": ep, "key": key, "ja": s, "v": VERSION, "seen": today}, ensure_ascii=False))
        if out:
            try:
                os.makedirs(os.path.dirname(f), exist_ok=True)
                with open(f, "a", encoding="utf-8") as fh:
                    fh.write("\n".join(out) + "\n")
                ctx.log.info(f"[primer] noted {len(out)} untranslated string{'s' if len(out) != 1 else ''} ({ep})")
            except OSError as e:
                ctx.log.warn(f"[primer] untranslated text not noted: {e}")

    # Japanese left in a translated string: kana or kanji outside markup (a "・" bullet alone doesn't count)
    LEFT = re.compile(r"[぀-ヺー-ヿ㐀-鿿]")

    def still_japanese(self, s: str) -> bool:
        return bool(self.LEFT.search(re.sub(r"<[^>]+>", "", s)))

    def japanese_spots(self, root):
        """Where the Japanese strings are, taken before translating: (key path, container, key, original),
        skipping private subtrees and links. Translating replaces values in place, so each spot can be
        read again afterwards (untranslated)."""
        skip = self.__dict__.setdefault("_skip_key", {})  # key -> private or a link (keys repeat a lot)
        jp = self.JP.search
        out, stack = [], [("", root)]
        while stack:
            path, o = stack.pop()
            if isinstance(o, dict):
                for k, v in o.items():
                    if not isinstance(v, (str, dict, list)):
                        continue
                    s = skip.get(k)
                    if s is None:
                        s = skip[k] = bool(PRIVATE_KEYS.search(k) or k.endswith("_url") or k == "url")
                    if s or (k == "name" and path == "user"):
                        continue
                    if isinstance(v, str):
                        if jp(v):
                            out.append((re.sub(r"\d{3,}", "N", path + "/" + k if path else k), o, k, v))
                    else:
                        stack.append((path + "/" + k if path else k, v))
            else:
                for i, v in enumerate(o):
                    if isinstance(v, str):
                        if jp(v):
                            out.append((re.sub(r"\d{3,}", "N", path), o, i, v))
                    elif isinstance(v, (dict, list)):
                        stack.append((path, v))
        return out

    def untranslated(self, spots):
        """(key path, original) for each spot whose value is still Japanese after translating."""
        out = []
        for p, o, k, s in spots:
            try:
                t = o[k]
            except (KeyError, IndexError, TypeError):
                continue
            if isinstance(t, str) and self.still_japanese(t):
                out.append((p, s))
        return out

    def image_index(self) -> list[str]:
        """Relative paths of the English replacement images available, e.g. func_tutorial/job/pic_1.png."""
        d = ctx.options.primer_images
        out = []
        if d and os.path.isdir(d):
            for root, _, files in os.walk(d):
                for fn in files:
                    if fn.endswith(".png"):
                        out.append(os.path.relpath(os.path.join(root, fn), d).replace(os.sep, "/"))
        return sorted(out)

    def request(self, flow: http.HTTPFlow):
        # layout reports from the page script (see TEXT_SWAP): answered here, never forwarded
        if flow.request.pretty_host == HOST and flow.request.path.startswith("/__primer_debug"):
            try:
                with open(os.path.join(os.path.expanduser(ctx.options.confdir), "primer_debug.jsonl"), "a", encoding="utf-8") as f:
                    f.write(flow.request.get_text() + "\n")
            except OSError as e:
                ctx.log.warn(f"[primer] debug report not saved: {e}")
            flow.response = http.Response.make(204)
            return
        # English names for the current battle, requested by the battle page hook (BATTLE_HOOK)
        if flow.request.pretty_host == HOST and flow.request.path.startswith("/__primer_battle_dict"):
            q = flow.request.query.get("t")
            if q is not None:  # one string the battle page met that the dict lacked (rewards, labels...)
                body = json.dumps({"t": self.battle_lookup(q)}, ensure_ascii=True)
            else:
                body = json.dumps(getattr(self, "battle_dict", {}) or {}, ensure_ascii=True)
            flow.response = http.Response.make(200, body, {"Content-Type": "application/json", "Cache-Control": "no-store"})
            return
        # English replacement images, requested by the page script instead of the Japanese ones
        if flow.request.pretty_host == HOST and flow.request.path.startswith("/__primer_img/"):
            rel = flow.request.path.split("?")[0][len("/__primer_img/"):]
            d = ctx.options.primer_images
            p = os.path.realpath(os.path.join(d, rel)) if d else ""
            if d and p.startswith(os.path.realpath(d) + os.sep) and p.endswith(".png") and os.path.isfile(p):
                flow.response = http.Response.make(200, open(p, "rb").read(), {"Content-Type": "image/png", "Cache-Control": "max-age=3600"})
                return
            m = self.NAME_IMG.match(rel)
            png = self.name_picture(m.group(1)) if m else None
            if png:
                flow.response = http.Response.make(200, png, {"Content-Type": "image/png", "Cache-Control": "max-age=3600"})
                return
            # no English version: send the page back to the original picture (the app's own cache or the game host)
            orig = flow.request.query.get("o") or ""
            if re.match(r"^(https?://(127\.0\.0\.1:\d+/cache\?|dff\.sp\.mbga\.jp/dff/static/)|/dff/static/)", orig):
                flow.response = http.Response.make(302, b"", {"Location": orig, "Cache-Control": "no-store"})
            else:
                flow.response = http.Response.make(404)

    def running(self):
        ctx.log.info(f"[primer] Primer {VERSION}")
        imgs = ctx.options.primer_images
        cards = sum(len(fs) for _, _, fs in os.walk(imgs)) if imgs and os.path.isdir(imgs) else 0
        if cards:
            ctx.log.info(f"[primer] tutorial cards: {cards} built")
        else:
            ctx.log.info("[primer] tutorial cards not built yet (optional): run cards/build_cards.py")
        if ctx.options.primer_update_check and os.path.isdir(os.path.join(REPO, ".git")):
            threading.Thread(target=self.check_updates, daemon=True).start()

    def check_updates(self):
        """Tell the user when the Primer repository has newer volumes or code. Never pulls by itself:
        an update can change the proxy code, so the user decides when to take it."""
        # never prompt for a login (a private repo with expired credentials would otherwise pop up
        # Git Credential Manager on every start); a failed fetch just means no update notice
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")

        def git(*args):
            return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, timeout=60, env=env)
        try:
            if git("fetch", "--quiet").returncode:
                return  # offline, or no access: say nothing
            r = git("rev-list", "--count", "HEAD..@{u}")
            n = int(r.stdout.strip() or 0) if r.returncode == 0 else 0
            if n:
                files = git("diff", "--stat", "--compact-summary", "HEAD..@{u}", "--", "volumes", "cards").stdout.strip().splitlines()
                what = files[-1].strip() if files else ""
                ctx.log.warn(f"[primer] {n} update{'s' if n != 1 else ''} available{' (' + what + ')' if what else ''}: "
                             f"run 'git pull' in {REPO}, then restart mitmdump (and rerun cards/build_cards.py if cards changed)")
            else:
                ctx.log.info("[primer] translations are up to date")
        except Exception:  # no git, offline, or mitmproxy shutting down mid-check: it's only a courtesy
            pass

    def configure(self, updated):
        if "primer_volumes" in updated:
            self.reload()

    def volumes_mtime(self) -> float:
        d = ctx.options.primer_volumes
        try:
            return max([os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d)] + [os.path.getmtime(d)])
        except (OSError, ValueError):
            return 0.0

    def reload(self):
        self.tables = {}
        self.patterns = []
        self._fallback_cache = {}
        self.loaded_at = self.volumes_mtime()
        d = ctx.options.primer_volumes
        if not d or not os.path.isdir(d):
            ctx.log.warn(f"[primer] no volumes directory: {d!r}")
            return
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".json"):
                continue
            try:
                v = json.load(open(os.path.join(d, fn), encoding="utf-8"))
                if v["kind"] == "pattern":
                    self.patterns += [(re.compile(rx, re.S), out) for rx, out in v["entries"]]
                    continue
                self.tables.setdefault(v["kind"], {}).update({str(k): s for k, s in v["entries"].items()})
            except (OSError, ValueError, KeyError) as e:
                ctx.log.warn(f"[primer] skipped {fn}: {e}")
        ctx.log.info(f"[primer] volumes: {', '.join(f'{k} {len(t)}' for k, t in self.tables.items())}")

    def response(self, flow: http.HTTPFlow):
        if flow.request.pretty_host != HOST or not flow.response:
            return
        path = flow.request.path.split("?")[0]
        if self.volumes_mtime() > getattr(self, "loaded_at", 0):  # volumes edited: pick them up
            self.reload()
        # otherwise the API only: other static files (layouts, art) carry content hashes
        if not path.startswith("/dff/") or path.startswith("/dff/static/"):
            return
        # Battles are hands-off. The battle client reports an encrypted result that the server
        # checks against the battle data it sent; with that data (or the battle page) rewritten,
        # every win came back "is_cheated": 1 and was voided. Leave anything battle-related
        # exactly as the server sent it.
        if BATTLE_RX.search(path):
            if ctx.options.primer_battle_text:
                self.battle_text(flow, path)  # reads the battle data, never changes it
            return
        ctype = flow.response.headers.get("content-type") or ""
        if "html" in ctype:
            self.shell(flow, path)
            return
        if "json" not in ctype:
            return
        try:
            j = json.loads(flow.response.get_text())
        except (ValueError, TypeError):
            return
        self.see_player(j)
        try:
            spots = self.japanese_spots(j) if ctx.options.primer_seen else None
        except Exception:
            spots = None
        n = 0
        # dungeon names by id (the dungeon list)
        if path == "/dff/world/dungeons":
            names = self.tables.get("dungeon", {})
            for d in j.get("dungeons") or []:
                en = names.get(str(d.get("id")))
                if en and isinstance(d.get("name"), str):
                    d["name"] = en
                    n += 1
        # exact phrases anywhere: any string value that is exactly a known Japanese name
        n += self.phrases(j)
        self.learn_names(j)
        try:
            if spots:
                self.note_untranslated(path, self.untranslated(spots))
        except Exception as e:  # noting is a side job: never let it break a response
            ctx.log.warn(f"[primer] untranslated text not noted: {e}")
        if n:
            flow.response.set_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")))
            self.stats[path] = self.stats.get(path, 0) + n
            ctx.log.info(f"[primer] {path}: {n} strings")

    # Hero name pictures (buddy/<id>/name.png, 124x24, drawn under hero icons): the proxy remembers each
    # hero's English name from the data it has just translated and draws an English picture on request.
    NAME_IMG = re.compile(r"buddy/(\d+)/name\.png$")

    def _names_file(self):
        return os.path.join(os.path.expanduser(ctx.options.confdir), "primer_hero_names.json")

    def hero_names(self) -> dict:
        if not hasattr(self, "_hero_names"):
            try:
                self._hero_names = json.load(open(self._names_file(), encoding="utf-8"))
            except (OSError, ValueError):
                self._hero_names = {}
        return self._hero_names

    def learn_names(self, root):
        names, new = self.hero_names(), 0
        stack = [root]
        while stack:
            o = stack.pop()
            if isinstance(o, dict):
                m = self.NAME_IMG.search(str(o.get("name_image_path") or ""))
                nm = o.get("name")
                # never the player character (named after the account): it keeps the game's own picture
                if (m and isinstance(nm, str) and nm and not self.JP.search(nm) and PLAYER not in nm
                        and nm.strip() != self.player_name() and m.group(1) != "10000200" and names.get(m.group(1)) != nm):
                    names[m.group(1)] = nm
                    new += 1
                stack.extend(v for v in o.values() if isinstance(v, (dict, list)))
            elif isinstance(o, list):
                stack.extend(o)
        if new:
            try:
                with open(self._names_file(), "w", encoding="utf-8") as f:
                    json.dump(names, f, ensure_ascii=False)
            except OSError:
                pass

    def name_picture(self, hero_id: str):
        """PNG bytes of an English hero-name picture, or None (unknown hero, or Pillow unavailable)."""
        name = self.hero_names().get(hero_id)
        if not name:
            return None
        cache = self.__dict__.setdefault("_name_png", {})
        if name in cache:
            return cache[name]
        try:
            from PIL import Image, ImageDraw, ImageFont
            import io
        except ImportError:
            return None
        W, H = 124, 24
        font = None
        for size in range(18, 8, -1):
            for fn in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
                try:
                    font = ImageFont.truetype(fn, size)
                    break
                except OSError:
                    font = None
            if font is None:
                font = ImageFont.load_default()
                break
            if font.getbbox(name)[2] <= W - 6:
                break
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        l, t, r, b = d.textbbox((0, 0), name, font=font, stroke_width=2)
        d.text(((W - (r - l)) / 2 - l, (H - (b - t)) / 2 - t), name, font=font, fill=(255, 246, 222, 255),
               stroke_width=2, stroke_fill=(46, 40, 40, 255))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        cache[name] = buf.getvalue()
        return cache[name]

    # The shell page carries the interface string table: <script id="text-master">{id: text}</script>.
    # Each value is replaced by the "ui" volume (Japanese text -> English), else by a phrase.
    TEXT_MASTER = re.compile(r'(<script[^>]*id="text-master"[^>]*>)(.*?)(</script>)', re.S)

    def battle_text(self, flow, path):
        """Experimental English battle text without touching battle data.

        get_battle_init_data is only READ: its Japanese strings are translated on a private copy into
        self.battle_dict, which the battle page fetches from /__primer_battle_dict. The battle page
        (/dff/battle/) gets BATTLE_HOOK, which swaps text inside the renderer's setText commands just
        before they are drawn. The response bodies the server's checks are based on stay byte-identical."""
        ctype = flow.response.headers.get("content-type") or ""
        if path.endswith("get_battle_init_data") and "json" in ctype:
            try:
                copy = json.loads(flow.response.get_text())
            except (ValueError, TypeError):
                return
            before = []

            def walk(o):
                if isinstance(o, dict):
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
                elif isinstance(o, str) and self.JP.search(o):
                    before.append(o)
            walk(copy)
            box = {"x": list(before)}
            self.phrases(box)  # same lookups as everywhere else, on a throwaway copy
            self.battle_dict = {a: self.named(b) for a, b in zip(before, box["x"]) if a != b and not self.JP.search(b)}
            # the scripts turn the data's {n} line-break marker into a real newline before drawing
            self.battle_dict.update({a.replace("{n}", "\n"): b.replace("{n}", "\n") for a, b in list(self.battle_dict.items()) if "{n}" in a})
            ctx.log.info(f"[primer] battle text: {len(self.battle_dict)} of {len(before)} strings ready (data untouched)")
            try:  # what stayed Japanese, from the private copy (key paths kept, private subtrees skipped)
                self.note_untranslated(path, [(k, s) for k, _, _, s in self.japanese_spots(copy) if s not in self.battle_dict])
            except Exception as e:
                ctx.log.warn(f"[primer] untranslated text not noted: {e}")
        elif path.startswith("/dff/battle/") and "html" in ctype:
            html = flow.response.get_text() or ""
            if "<head>" in html:
                flow.response.set_text(html.replace("<head>", "<head>" + BATTLE_HOOK, 1))
                ctx.log.info("[primer] battle page: text hook added")

    COUNT = re.compile(r"^(.*?)\s*([×✕x])\s*([0-9,]+)$")
    HTML_SPLIT = re.compile(r"(<[^>]+>|\n)")

    def html_lines(self, v: str):
        """English for a multi-line HTML message (<br>-separated notes, reward lists) when EVERY Japanese
        line translates (phrases, ui, templates, patterns); otherwise None and the text is left alone."""
        if "<" not in v or not self.JP.search(v):
            return None
        out = []
        for seg in self.HTML_SPLIT.split(v):
            if not seg or seg.startswith("<") or seg == "\n" or not self.JP.search(seg):
                out.append(seg)
                continue
            core = seg.strip()
            lead, trail = seg[:len(seg) - len(seg.lstrip())], seg[len(seg.rstrip()):]
            en = ((self.tables.get("phrase") or {}).get(core) or (self.tables.get("ui") or {}).get(core)
                  or (self.tables.get("template") or {}).get(core) or self.piece(core))
            if not en or self.JP.search(en):
                return None
            out.append(lead + en + trail)
        return "".join(out)

    def battle_lookup(self, s: str):
        """English for one string drawn in battle (or None): exact tables, then patterns; "<item> × 10"
        and "1500ギル" are split and rebuilt. Local only: answered by the proxy, never sent to the server."""
        if not isinstance(s, str) or not self.JP.search(s):
            return None
        # the page may have fetched its dict before this battle's data arrived (a stale or empty copy):
        # the current battle's dict answers first
        d = getattr(self, "battle_dict", None) or {}
        if s in d or s.strip() in d:
            return d.get(s) or d.get(s.strip())
        cache = self.__dict__.setdefault("_battle_cache", {})
        if s in cache:
            return cache[s]

        def one(t):
            t = t.strip()
            if not t:
                return t
            m = self.COUNT.match(t)
            if m and self.JP.search(m.group(1)):
                b = one(m.group(1))
                return b and f"{b} × {m.group(3)}"
            m = re.match(r"^([0-9,]+)\s*ギル$", t)
            if m:
                return f"{m.group(1)} Gil"
            en = ((self.tables.get("phrase") or {}).get(t) or (self.tables.get("ui") or {}).get(t)
                  or (self.tables.get("template") or {}).get(t) or self.piece(t))
            return en if en and not self.JP.search(en) else None

        en = one(s) if "\n" in s.strip() else None  # whole multi-line messages first (battle message table)
        if en is None:
            lines = s.split("\n")
            out = [one(x) if self.JP.search(x) else x for x in lines]
            en = None if any(o is None for o in out) else "\n".join(out)
        en = self.named(en) if en is not None else None
        if en is not None:  # misses aren't cached: the next battle's dict may have them
            cache[s] = en
        return en

    SHELL_NAME = re.compile(r'("(?:name|title|series_formal_name)":")((?:[^"\\]|\\.)*)"')

    def shell(self, flow, path):
        html = flow.response.get_text() or ""
        m = self.TEXT_MASTER.search(html)
        if m:
            try:
                table = json.loads(m.group(2))
            except ValueError:
                table = None
            if table is not None:
                ui = self.tables.get("ui") or {}
                by_id = self.tables.get("ui_id") or {}
                ph = self.tables.get("phrase") or {}
                n = 0
                original = dict(table)
                for k, v in table.items():
                    if isinstance(v, str):
                        en = by_id.get(k) or ui.get(v) or ph.get(v.strip()) or self.html_lines(v)
                        if en:
                            table[k] = self.named(en)
                            n += 1
                try:
                    self.note_untranslated("shell:text-master", [(k, original[k]) for k, v in table.items()
                                                                 if isinstance(v, str) and self.still_japanese(v)])
                except Exception as e:
                    ctx.log.warn(f"[primer] untranslated text not noted: {e}")
                if n:
                    body = json.dumps(table, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
                    html = html[: m.start(2)] + body + html[m.end(2):]
                    ctx.log.info(f"[primer] {path}: {n} interface strings")
        # The shell also embeds game data as \u-escaped JSON (worlds, events): event dungeon lists use
        # those world names, so translate the display names in it the same way as in API responses
        def _name(mm):
            try:
                s = json.loads('"' + mm.group(2) + '"')
            except ValueError:
                return mm.group(0)
            if not self.JP.search(s) or s.strip() == self.player_name():  # never the account's own name
                return mm.group(0)
            en = self.piece(s.strip())
            if not en or self.JP.search(en):
                return mm.group(0)
            return mm.group(1) + json.dumps(self.named(en), ensure_ascii=True)[1:-1].replace("/", "\\/") + '"'
        html, k = self.SHELL_NAME.subn(_name, html)
        # Template text (dialogs, tabs, buttons) is drawn by the game's templates bundle, which the
        # app's native downloader fetches outside the proxy (docs/FEASIBILITY.md). Instead, a small
        # script in the shell page swaps known Japanese text nodes for English as they appear.
        tpl = {**(self.tables.get("dom") or {}), **(self.tables.get("template") or {})}
        if tpl and "<head>" in html:
            data = json.dumps(tpl, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
            data = data.replace(PLAYER, json.dumps(self.player_name(), ensure_ascii=True)[1:-1].replace("</", "<\\/"))
            dbg = json.dumps([t.strip() for t in ctx.options.primer_debug.split(",") if t.strip()], ensure_ascii=True)
            imgs = json.dumps(self.image_index(), ensure_ascii=True)
            html = html.replace("<head>", "<head>" + TEXT_SWAP.replace("__DICT__", data).replace("__DEBUG__", dbg).replace("__IMGS__", imgs), 1)
            ctx.log.info(f"[primer] {path}: text swap with {len(tpl)} entries")
        flow.response.set_text(html)

    # Sentence patterns: "^(.+)を(\d+)回クリアしよう$" -> "Clear {1} {2} times". Each captured piece is
    # translated on its own (numbers and markup kept, bracketed names looked up, "or" lists split);
    # if any piece stays Japanese the whole string is left as it was.
    JP = re.compile(r"[぀-ヿ㐀-鿿]")
    BRACKETS = {"「": ("「", "」", "\""), "『": ("『", "』", "\""), "【": ("【", "】", "[")}
    CONTINUES = re.compile(r"(?:Raises|Lowers|Grants|Shortens|Removes|Restores|Ends|For|With|After|Triggers|Attaches|Unlimited|Each|Every|Using|When|If|High|Medium|Low|Reduces|Sets|Heals|Fills|Absorbs|Inflicts|Interrupts|Changes|Boosts|Makes|Lets|Mimics|Revives|Once|On|At|Level|The|Its|Huge|Large|Medium|Small|Damage|Tiny|A|An)\b")
    TAG = re.compile(r"(<[^<>]+>)")
    SPACE_BEFORE_TAG = re.compile(r"(?<=[A-Za-z0-9,.:;!?)\]\"'])(?=<(?!br\b|/)[^<>]+>)")
    SPACE_AFTER_TAG = re.compile(r"(</[a-z]+>)(?=[A-Za-z0-9(\[\"])")
    PLUS = re.compile(r"[+＋](?![^()（）\[\]【】「」]*[)）\]】」])")

    def by_pattern(self, s: str):
        multi = "<br>" in s or "\n" in s
        plus = "+" in s or "＋" in s
        # long single strings skip the regexes; long multi-line ones (Help pages) and effect lines
        # joined with "+" are still split
        if not self.patterns or (len(s) > 300 and not multi and not plus and "<" not in s) or not self.JP.search(s):
            return None
        if s in self._fallback_cache:
            return self._fallback_cache[s]
        out = None
        if multi:
            # several lines (a sentence and its notes): translate each line on its own first, so a
            # pattern's (.+?) can't swallow a line break and stitch two lines into one sentence
            bits = re.split(r"((?:\s*<br>\s*|\s*\n\s*)+)", s)
            done = []
            for i, b in enumerate(bits):
                if i % 2 or not self.JP.search(b):
                    done.append(b)
                    continue
                t = b.strip()
                en = (self.tables.get("phrase") or {}).get(t) or (self.tables.get("ui") or {}).get(t) or self.by_pattern(t)
                if en is None:
                    done = None
                    break
                done.append(b.replace(t, en))
            out = "".join(done) if done else None
        if out is None and len(s) <= 300:
            # whole-string patterns (some span a <br> on purpose)
            for rx, tmpl in self.patterns:
                m = rx.match(s.strip())
                if not m:
                    continue
                parts = [self.piece(g or "") for g in m.groups()]
                if all(p is not None for p in parts):
                    out = tmpl
                    for i, p in enumerate(parts, 1):
                        out = out.replace("{%d}" % i, p)
                    # optional pieces that came out empty leave doubled or stray spaces
                    out = re.sub(r" {2,}", " ", out)
                    out = re.sub(r" ([,)\]])", r"\1", re.sub(r"([(\[]) ", r"\1", out)).strip()
                    break
                # a match whose pieces don't all translate falls through to the next pattern, so a
                # generic shape early in the list doesn't shadow a more specific one
        if out is None and not multi and "<" in s and self.TAG.search(s):
            # a line with markup (news posts, Help pages): translate each text node between tags on
            # its own, leaving the tags as they are (all or nothing)
            bits = self.TAG.split(s)
            if len(bits) > 1:
                done = []
                for i, b in enumerate(bits):
                    t = b.strip()
                    if i % 2 or not self.JP.search(t):
                        done.append(b)
                        continue
                    en = (self.tables.get("phrase") or {}).get(t) or (self.tables.get("ui") or {}).get(t) or self.by_pattern(t)
                    if en is None:
                        done = None
                        break
                    done.append(b.replace(t, en))
                out = "".join(done) if done else None
                if out:
                    # Japanese needs no spaces around inline tags; English does:
                    # "the event<span>X</span>is scheduled" -> "the event <span>X</span> is scheduled"
                    out = self.SPACE_BEFORE_TAG.sub(" ", out)
                    out = self.SPACE_AFTER_TAG.sub(r"\1 ", out)
        if out is None and plus and not multi:
            # effect lines: "clause+clause+clause", each translated on its own (all or nothing);
            # a "+" inside brackets or parentheses belongs to its clause
            bits = self.PLUS.split(s.strip())
            if len(bits) > 1:
                done = []
                for b in bits:
                    b = b.strip()
                    en = (self.tables.get("phrase") or {}).get(b) or self.by_pattern(b) if self.JP.search(b) else b
                    if en is None:
                        done = None
                        break
                    if done and re.match(self.CONTINUES, en):
                        en = en[0].lower() + en[1:]  # "… + raises …", not "… + Raises …"
                    en = re.sub(r"(, )(" + self.CONTINUES.pattern + ")", lambda m: m[1] + m[2][0].lower() + m[2][1:], en)
                    done.append(en)
                out = " + ".join(done) if done else None
        self._fallback_cache[s] = out
        return out

    def piece(self, g: str):
        ph = self.tables.get("phrase") or {}
        if g.isdecimal():  # full-width digits too (isdigit() would also accept ①, which int() rejects)
            return str(int(g))
        if not self.JP.search(g):
            return g
        if g in ph:
            return ph[g]
        if g in (self.tables.get("ui") or {}):
            return self.tables["ui"][g]
        for open_, (o, c, q) in self.BRACKETS.items():
            if g.startswith(o) and g.endswith(c):
                inner = self.piece(g[1:-1])
                close = "]" if q == "[" else q
                if inner is not None:
                    return q + inner + close
                # 「A」or「B」 also starts and ends with brackets: fall through to the "or" split
        if "or" in g:
            bits = [self.piece(b) for b in g.split("or")]
            return None if any(b is None for b in bits) else " or ".join(bits)
        return self.by_pattern(g)

    def phrases(self, root) -> int:
        table = self.tables.get("phrase") or {}
        effects = self.tables.get("effect") or {}
        if not table and not effects:
            return 0
        count = 0
        stack = [root]
        while stack:
            o = stack.pop()
            # an object named after a known ability, soul break or relic: its description becomes the
            # English effect line (checked before the name itself is translated)
            if isinstance(o, dict) and isinstance(o.get("name"), str) and isinstance(o.get("description"), str):
                fx = effects.get(o["name"].strip())
                if fx:
                    o["description"] = self.named(fx)
                    count += 1
            items = o.items() if isinstance(o, dict) else enumerate(o)
            for k, v in list(items):
                # link fields are used as addresses even when the server fills them with text
                # (labyrinth tip_battle.wiki_guide_url holds the boss tip): never rewrite them
                if isinstance(k, str) and (k.endswith("_url") or k == "url"):
                    continue
                if isinstance(v, str):
                    en = (table.get(v.strip()) or self.by_pattern(v) or self.broken(v, table) or self.list_items(v, table)) if v else None
                    if en:
                        o[k] = self.named(en)
                        count += 1
                elif isinstance(v, (dict, list)):
                    stack.append(v)
        return count

    # HTML lists (boss tips, guide notes) mark single words with <span>s, so text nodes are sentence
    # fragments: translate each <li>'s plain text as a whole, dropping its inner markup. Items with no
    # translation are left as they were.
    LI = re.compile(r"(<li\b[^>]*>)(.*?)(</li>)", re.S)

    def list_items(self, v: str, table: dict) -> str | None:
        if "<li" not in v:
            return None
        hit = False

        def one(m):
            nonlocal hit
            plain = re.sub(r"<[^>]+>", "", m.group(2)).strip()
            en = self.JP.search(plain) and (table.get(plain) or self.by_pattern(plain))
            if not en:
                return m.group(0)
            hit = True
            return m.group(1) + html_mod.escape(en, quote=False) + m.group(3)

        out = self.LI.sub(one, v)
        return out if hit else None

    # Display names split for tight panels carry a "{n}" line break ("ファブラ・{n}ガーディアン"):
    # look the name up without it and put the break back at the space nearest the middle.
    @staticmethod
    def broken(v: str, table: dict) -> str | None:
        if "{n}" not in v:
            return None
        en = table.get(v.replace("{n}", "").strip())
        if not en:
            return None
        spaces = [i for i, c in enumerate(en) if c == " "]
        if not spaces:
            return en
        i = min(spaces, key=lambda i: abs(i - len(en) / 2))
        return en[:i] + "{n}" + en[i + 1:]


addons = [Primer()]
