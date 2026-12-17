# Animator sources

All of these were opened on 2026-12-08. Rules are paraphrased.

- **John Lasseter, "Principles of Traditional Animation Applied to 3D Computer Animation"** (SIGGRAPH 1987). A legitimate copy is on a UC Irvine course page: https://www.ics.uci.edu/~fowlkes/class/ics162/exercises/lasseter.pdf
  - Also free via the ACM archive (pre-2000, opened in 2022): DOI 10.1145/37401.37407
  - Covers 11 principles with 3D advice, the head-turn timing table, spline overshoot fixes, path-of-action splines, layered animation
- **easings.net** (Penner formulas; the site's code is GPL, so port the math, not the code): https://easings.net/
- **MDN easing functions** (cubic-bezier = one Bezier key segment; `steps()` = twos and holds; `linear()` holds and dips):
  - https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Values/easing-function
  - https://developer.mozilla.org/en-US/blog/custom-easing-in-css-with-linear/
- **three.js issue #9506** (one continuous curve beats a patchwork of eased pieces): https://github.com/mrdoob/three.js/issues/9506
- **Cartoon Brew, Mark Waring on *Isle of Dogs*:** https://www.cartoonbrew.com/feature-film/isle-dogs-animation-director-mark-waring-explains-animate-wes-anderson-film-157358.html
- **Den of Geek, the *Fantastic Mr. Fox* animators:** https://www.denofgeek.com/movies/fantastic-mr-fox-animators-interview-ian-mckinnon-andy-biddle-and-andy-ghent/
- **BFI, Henry Selick:** https://www.bfi.org.uk/sight-and-sound/interviews/stop-motion-henry-selick-coraline
- **Wikipedia, "Twelve basic principles of animation"** (page-cited to *The Illusion of Life*): https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation

**Dropped from `docs/roles.txt`:**
- Stanford CS248 deck: a thin restatement of Lasseter.
- MIT 6.837 lecture 6: a skinning lecture with only 2 slides on the principles.
- The three.js manual.

**Gaps.** Frame counts for takes, holds and settles; wordless acting (eye darts, the beat before an action); comedy timing. The real references are paywalled:
- Williams, *The Animator's Survival Kit*
- Whitaker & Halas, *Timing for Animation*
- Thomas & Johnston, *The Illusion of Life*
- Lord & Sibley, *Cracking Animation*
- Ed Hooks, *Acting for Animators*
