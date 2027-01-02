# What the movement checks are based on

Use this for research and model changes. The thresholds in the scripts are Playloom screening choices for repeatable game tests. A study's participants, task and camera limit how far its measurements generalize. Use the actual actor, equipment and move when setting project targets.

## Staging and perception

- [Lasseter, SIGGRAPH 1987](https://users.cs.northwestern.edu/~animation/Lasseter_1987.pdf) connects anticipation, timing, arcs, overlap and staging across drawn and spatial animation. [Cartwright, GDC](https://media.gdcvault.com/gdcchina14/presentations/833784_MarielCartwright_PowerfulAndEffective_EN.pdf) applies selective posing and spacing to fighting games. Reserve holds for readable events. Preserve responsiveness under player input.
- [Pražák et al., footskate perception](https://mprazak.info/assets/sca2011.pdf) and [Kovar et al., contact cleanup](https://research.cs.wisc.edu/graphics/Gallery/kovar.vol/Cleanup/) motivate measuring drift across an entire plant. [Epic's Lyra example](https://dev.epicgames.com/documentation/unreal-engine/animation-in-lyra-sample-game-in-unreal-engine) matches starts, stops and landings to gameplay travel. Check the result after blending.
- [Reitsma and Pollard, ballistic motion errors](https://graphics.cs.cmu.edu/?p=596) tested differences in viewers' sensitivity to altered jumps. A single smoothness score cannot determine acceptability.

## Anatomy, balance and contact

- [Akhter and Black, CVPR 2015](https://www.cv-foundation.org/openaccess/content_cvpr_2015/html/Akhter_Pose-Conditioned_Joint_Angle_2015_CVPR_paper.html) show how admissible joint configurations depend on the surrounding pose. Compare local axes against a pose-specific reference. [Flash and Hogan](https://www.jneurosci.org/content/jneuro/5/7/1688.full.pdf) model smooth multijoint reaching. A smooth reach is a poor template for impact.
- [Hof, Gazendam and Sinke](https://pubmed.ncbi.nlm.nih.gov/15519333/) include mass-center velocity in a simplified dynamic balance model. [Whole-body reach experiments](https://pubmed.ncbi.nlm.nih.gov/9512378/) motivate checking anticipatory support. [Zhang et al.](https://pubmed.ncbi.nlm.nih.gov/10776901/) studied how multiple joints absorb landing energy under different conditions.
- [OpenSim inverse dynamics](https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim/pages/53088203) explains the model, movement and external loads needed for torque estimates. Do not report invented forces from film. [Baraff, rigid contact](https://www.cs.cmu.edu/~baraff/pbm/rigid2.pdf) motivates momentum and lever-arm checks. [Box2D collision documentation](https://box2d.org/documentation/md_collision.html) describes rotational misses in time-of-impact computations.
- [Murase et al., kendo](https://www.jstage.jst.go.jp/article/ijshs/15/0/15_201611/_article/-char/en) measured a particular approach and strike. [Schorah et al.](https://pubmed.ncbi.nlm.nih.gov/25895860/) varied inertia in restricted rod swings. Apply the coordination and inertia lessons without imposing one timing on every weapon. [Zordan and Hodgins](https://graphics.cs.cmu.edu/?p=671) combine captured performances and dynamic response.

## Quiet motion and expression

- [Breathing and upright stance](https://pubmed.ncbi.nlm.nih.gov/22671566/) connects respiration with multijoint adjustments. [Türk and Calhoun](https://pubmed.ncbi.nlm.nih.gov/37522627/) report relationships between gestures, holds and information structure in Turkish narration. Use a performance-specific cue, never a universal ritual tempo.
- [Jörg et al. on fingers](https://www.cs.cmu.edu/~joergs/docs/Joerg10_FingerPerception.pdf) and [GENEA gesture evaluation](https://arxiv.org/abs/2303.08737) motivate separate checks for human likeness, coordination and suitability to the line. Arbitrary idle noise can obscure the intended hold.

## Mounted and unsupported motion

- [Horse gait timing](https://pubmed.ncbi.nlm.nih.gov/17210956/), [gait sequence diagrams](https://horses.extension.org/wp-content/uploads/2022/01/gaits_Smarsh_May-2021.pdf), [saddle and rider kinematics](https://pubmed.ncbi.nlm.nih.gov/19469236/) and [the horse–rider review](https://www.mdpi.com/2076-2615/13/24/3854) motivate separate hoof contacts, pelvis motion, stirrup support and rising diagonals.
- [Rotating coordinates](https://eng.libretexts.org/Bookshelves/Mechanical_Engineering/Mechanics_Map_%28Moore_et_al.%29/11%3A_Rigid_Body_Kinematics/11.5%3A_Rotating_Frame_Analysis) and [contact forces](https://openstax.org/books/university-physics-volume-1/pages/5-6-common-forces) motivate checking seat acceleration and deck-local contacts. A flying sword is a fictional moving platform. Its magical binding is a game rule.
- [FAA, Pilot's Handbook, chapter 5](https://www.faa.gov/sites/faa.gov/files/pilot_handbook_1.pdf) explains bank and load factor in coordinated level turns. [NASA on parabolic flight](https://www.nasa.gov/mission/parabolic-flight/) and [free fall](https://www.nasa.gov/aeronautics/aeronautics-stem/bga/free-falling-objects/) distinguish an unloaded cabin from ordinary seated support. [NASA's inertia demonstration](https://www.nasa.gov/wp-content/uploads/2023/03/newtons-first-law-of-motion-stemonstration-508.pdf) motivates persistent motion without push or thrust.
