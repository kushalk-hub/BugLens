# Retrieval evaluation — bugzilla-held-out

- Dataset: `C:\Users\kusha\OneDrive\Documents\BugLens\test.csv`
- Generated: 2026-10-22T15:33:30.854989+00:00
- Corpus: 31278 documents (31278 embedded)
- Queries: 1328 total, 0 evaluated, 0 skipped, 0 errored

## Metrics

| Metric | Value |
| --- | --- |
| Recall@10 | 0.0000 (0/0) |
| MRR@10 | 0.0000 |
| Precision@10 | 0.0000 |
| nDCG@10 | 0.0000 |
| Recall@1 | 0.0000 |
| Recall@3 | 0.0000 |
| Recall@5 | 0.0000 |

## Notes

- **proxy**: top-1 component agreement
- **scored**: 1321
- **same_component**: 208
- **same_component_rate**: 0.1575
- **note**: no relevance labels exist for the held-out split — this is a proxy, not a recall

## Misses

- `MOZTEST-6578` — Finalize yield syntax to match ES4/JS2 proposal
This tracks Python 2.5.  Currently we allow; ;   function f() 
- `MOZTEST-8050` — e10s HTTP: offline application cache
I actually know very little about how application caching (for offline mo
- `MOZTEST-5281` — [FIX]Add GetOwnerDocument on nsIContent or nsGenericElement
See comments in bug 211440; the idea is to add a; 
- `MOZTEST-7871` — Text editing broken in Firebug edit mode and other extensions
Getting reports that editing is broken in Firebu
- `MOZTEST-2411` — shockwave movies redraw improperly on mac(nsbeta3 rtm)
From Bugzilla Helper:; User-Agent: Mozilla/4.75 (Macint
- `MOZTEST-2120` — Cancelling the file picker causes crash
(note: the XP File Picker needs its own component); (note: i strongly 
- `MOZTEST-217` — [toolbox] [debugger] sidepanels dont show up after the toolbox is docked
1. Open debugger; 2. Undock the windo
- `MOZTEST-8680` — WebRTC crash [@ mozilla::NrIceCtx::GetGlobalAttributes]
Created attachment 661309; testcase; ; Console output 
- `MOZTEST-5027` — Margin value isnt always saved as entered
Margin value in Page Setup dialog isnt always saved as entered.; ; S
- `MOZTEST-3583` — crashes [@ SECITEM_CompareItem]
Crashes in SECITEM_CompareItem have been the #2 topcrash on the trunk since; 2
- `MOZTEST-7977` — No wheel scrolling anymore after playing embedded movie.
STR:; ; - Go to http://zaplog.nl/zaplog/article/draad
- `MOZTEST-7146` — Leaking nsThread and nsTimerImpl running full set of Mochitests
Created attachment 306809; nsTimerImpl and nsT
- `MOZTEST-3221` — realplayer launches seperately and embed player does not appear
used to work earlier; seen on 0612 trunk; ; st
- `MOZTEST-5883` — Malformed URIs are badly handled in xul error pages
Malformed URIs (ie; those where NS_NewURI throws) do not g
- `MOZTEST-4128` — (nsIURI) nsStandardURL::SetFileName doesnt recalculate mPath
For publishing; I came across this interesting bu
- `MOZTEST-7691` — Exploitable crash in [@txMozillaXSLTProcessor::TransformToDoc ]
Found on security focus; not sure where the or
- `MOZTEST-4874` — nsIStringEnumerator
it would be really great if we had specialized interfaces for arrays of AString; and ACStr
- `MOZTEST-5414` — [FIX]Crash on page with recursive frames
User-Agent:       Mozilla/5.0 (Windows; U; Windows NT 5.1; en-US; rv:
- `MOZTEST-4841` — print preview on huge page completely broken
steps to reproduce:; 1) load http://www.miva.com/docs/reference.h
- `MOZTEST-2285` — M17 crashes when loading the page with two load event listeners
<HTML>; <HEAD>; <SCRIPT>; window.addEventListe
- `MOZTEST-1250` — [BLOCKER] backspace in GFX text control crashes on event procesing in the PresShell
To reproduce:; ; Start up 
- `MOZTEST-6216` — eval(...) = ... gives invalid assignment lefthand side as a compile-time error instead of as a runtime error
U
- `MOZTEST-4648` — Active Accessibility: dont use name attribute for accessible name
Seemed like a good idea at the time :); ; Th
- `MOZTEST-2927` — infinite loop: promise passed as base type confuses iterator
I think I might understand whats going on with th
- `MOZTEST-2752` — post-install replace
Need to switch install logic to do in-use file replacement *after* the product; has shut 
- `MOZTEST-4248` — [FIX]`PRBool readError might be used uninitialized (bug 27609 leftovers)
Bug 27609 check-ins added two `PRBool
- `MOZTEST-2242` — style overflow: scroll crashes
Linux build 2000080505.; ; http://www.gigabeat.com; ; ; Mozilla starts loading 
- `MOZTEST-1735` — Closing all open browser windows disables key commands
1. Open Mozilla m13.; 2. Close the browser window; 3. T
- `MOZTEST-2482` — crash when plugin has an inline parent
This site uses flash; and loads totally different than in ns4. First; m
- `MOZTEST-1542` — drag events bubble up even when handled
drags (especially drag gestures) will continue to bubble to the top ev
- `MOZTEST-3388` — CVS builds failing in nsCopySupport.cpp
Trying to build from CVS on RH7.1; Im seeing:; nsCopySupport.cpp; c++ 
- `MOZTEST-789` — Crash in XIF code outputting text or HTML
To reproduce:; apprunner -editor; Apprunner loads plain text editor 
- `MOZTEST-5578` — Mozilla not exposing MSAA info on release builds
MSAA SDK tools and screen readers are not working with releas
- `MOZTEST-3101` — crash after clicking on link in an Image Map - Trunk [@ NS_MakeAbsoluteURI][@ gklayout!nsQueryReferent::operat
- `MOZTEST-6435` — Spell checker marks word as partially wrong
Sometimes the spell checker underlines a word partially.; Cant fin
- `MOZTEST-189` — Australis tabs Windows lightweight theme support
Created attachment 683776; WIP 1 bitrotten patch giving an id
- `MOZTEST-1801` — cant set font across paragraphs and images
using 2/15 build of mozilla; ; 1) launch mozilla; 2) launch editor;
- `MOZTEST-4134` — Changing menu item label doesnt update item
Forgot to check the changing of an items |label| attribute in the 
- `MOZTEST-7495` — TM: Wrong value for (0 in [3])
js> for (let j = 0; j < 5; ++j) print( + (0 in [3]));; true; true; false; false
- `MOZTEST-7060` — update MathML font documentation
http://groups.google.com/group/mozilla.dev.tech.mathml/msg/d07faab25b48035c p
