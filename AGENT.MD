
---
# AGENT.MD INSTRUCTION
---

INSTRUCTION FOR ANY AI TOUCHING THIS PROJECT TO ALWAYS FOLLOW

    -   Do not run any makemigration or migrate command
    -   do not eun any git comment or edit git history, you can read from it only
    -   look for useful resources at online relating to this kind of project
    -   do not ever assume , ask question first
    -   utilize django template tags efficiently in this project e.g escapejs, linebreaker etc
    -   avoid overbuildingg features beyond realistic scope, creativity is allowed but only essentials
    - try to use as simple alternative as possible and avoid using as CORE COMPLICATED SYSTEM DESIGN PROINCPLES
    - abstraction should be used only when due e.g when more than one entity use that object
    - ALWAYS COMMENT ALL CODE PROPERLY: every file, function, class, setting and non-obvious line (Python, templates, CSS and JavaScript). Models follow DOCS/DATA.MD section 1.1. Plain English, short sentences, say why and not only what. Never strip comments from existing code unless the owner asks
    - rate limiting and caching rules are in DOCS/SYSTEM_DESIGN.MD. Use the helpers in SERVICE_INTERNAL/abstract.py and do not write new ones
    - email confirmation is a signed link only. Never build OTP codes
    - response deadline: 1 minute when DEBUG is on (DEMO_MODE), 48 hours fixed in settings.py otherwise

## FRONTEND GUIDE
AVOID:
-   purple gradient
-   pill shaded buttons
-   fake reviews or fake metrics
-   vague hero text
-   emoji icons
-   em dashes
-   hover top scrolling animations
-   AI slop photos
-   AI copy
-   cursor animation
-   fake counters
-   minimize rounded border constant usage as round edge borders for buttons & parallelogram shaped borders for label should be considered
-   do not put any stupid or irelevant eyebrow above my carousel

OTHERS:
    -   Remove "made with AI tag"
    - AVOID THIS AI WIRITNGS : (1)overexplaining simple terms (2) unnnecessary praise
## GENERAL PAGE FIX - MOBILE
-   remove horizontal scrolling
-   increase tap target size
-   stop text overflow
-   simpify form 
-   buttons in thumb reach
-   clickable phone numbers
-   prevent popups covering the entire screen
-   optimize for slow connection
-   test on different screen sizes
-   check for potrait and landscapelanscape mode
-   eliminate jump while loading

MOST IMPORTANTLY
-   MAKE NO MISTALE

look into the [doc/](docs/) folder FOR ADDITIONAL guidance 


LASTLY NEVER FORGET : **humaize worings and stop using generic ai slop word articulation: https://github.com/blader/humanizer**


## DESIGN AND WRITING SKILLS (MANDATORY)

Both skills are saved in the project. Read them before building any page or writing any interface text.

-   Design: `.agents/skills/frontend-design/SKILL.md` (source: https://github.com/anthropics/skills). Before writing code for a page, write a short design plan (named hex colours, type roles, layout sketch, principles) and check it against UI.MD and the brief. Build, then critique with a screenshot at 360px and 1280px.
-   Writing: `.agents/skills/humanizer/SKILL.md` (source: https://github.com/blader/humanizer). Run every piece of interface text, email text and doc text through it before saving.
-   If a skill and DOCS/UI.MD disagree, UI.MD wins (palette, font, 4px radius, no gradients, no hover lift, no parallax, no chart libraries). The skills decide everything UI.MD leaves open: layout, composition, type scale use, spacing rhythm and the single memorable element of each page.