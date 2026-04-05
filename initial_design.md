Then the design is coherent. The right v1 is a top-down 2D marble race with physically valid rigid-body motion, but with one intentionally high-variance section created by geometry and elastic collisions rather than fake randomness.

Here is the shape I'd lock in.

## Core Rules

- Multiple release lanes at the start, one marble per lane.
- All marbles release on the same tick when `S` is pressed.
- No gravity.
- Motion comes from launch impulse, restitution, friction, and collisions only.
- `R` resets the world to a ready state.
- We track:
  - first finisher
  - full finishing order
  - marbles still in play

## Physics Direction

Use a real 2D physics engine and keep the randomness emergent, not invented.

That means:

- Circle marbles with proper mass, radius, elasticity, and friction
- Static walls/segments/polygons/circular pegs
- Specular reflection behavior coming from collision normals and restitution
- Global damping to prevent endless motion
- No per-frame "random nudges" in the normal track

This preserves your "physics need obeying" requirement.

## Where randomness should come from

You said you do not want only a tiny amount of randomness. Good. The right way is to create one obstacle zone where tiny state differences amplify naturally.

That section should be a **bumper garden / peg chaos field**:

- Dense cluster of circular bumpers
- A wide enough entry so all marbles can enter cleanly
- Several possible exits
- High elasticity on bumpers
- Moderate wall friction so marbles don't ricochet forever
- Symmetry broken slightly so it is not perfectly mirrored and predictable

This gives fair randomness:

- Same rules for every marble
- No hidden dice roll
- Different outcomes emerge from real collisions and marble-marble interactions

That is much better than injecting fake noise.

## Track Layout

I'd make the course medium-length with 4 sections:

1. Start manifold
   - 4 to 6 release lanes
   - Parallel narrow channels
   - Equal lane length so the start is fair
   - Small gate opening into the main course

2. Fast deflector section
   - Angled barriers
   - Clean specular reflections
   - A first opportunity for lane changes
   - Mostly deterministic

3. Chaos section
   - Circular bumper garden
   - Some peg spacing tight enough to cause strong divergence
   - Marbles can collide with each other here as well
   - This is the main source of race variability

4. Finish funnel
   - Geometry narrows back down
   - A couple of final choice paths
   - Finish line sensor across a short common corridor
   - Rankings become easy to detect and visually clear

That gives a race that is neither too short nor sprawling.

## Track presets

The three presets should be structurally different, not just parameter tweaks.

### Balanced

This is the default all-round track.

- Fair multi-lane release
- One clean deflector section with angled walls
- One medium-density bumper garden
- One finish funnel with 2 to 3 viable approaches
- Moderate speed, moderate bounce, moderate chaos

What it should feel like:

- Readable
- Competitive
- Good for first-time play
- Results vary, but not wildly

### Bouncy

This preset emphasizes crisp reflections and faster motion.

- Longer straight approaches into angled reflectors
- Fewer obstacles overall
- Higher wall and bumper elasticity
- More bank-shot behavior
- Smaller chaos zone than `Balanced`

What it should feel like:

- Faster
- Cleaner
- More pinball-like without flippers
- Easier to visually follow individual marbles

This preset is where specular-style reflections should show up most clearly.

### Chaos Garden

This is the high-variance preset.

- Clean release section so starts remain fair
- Short deterministic setup section
- Large dense peg/bumper field as the main event
- Multiple exits from the chaos region into the finish area
- More marble-marble interaction opportunities

What it should feel like:

- Unpredictable
- Dramatic lead changes
- Strongest sensitivity to tiny differences
- Best preset for later chaos-analysis ideas

The key is that each preset changes geometry first, tuning second:

- `Balanced` = mixed course
- `Bouncy` = reflection-driven course
- `Chaos Garden` = collision-amplification course

One preset should not be just "the same board but faster". Each one should have a genuinely different layout identity.

## Fairness

To keep it fair while still chaotic:

- All start lanes should be geometrically equivalent
- Same marble size and mass unless you explicitly want variants later
- Same launch speed for all lanes
- The chaos comes after a clean, fair release
- Avoid dead ends or traps unless you want DNFs

## Reset / Replay

`R` should:

- clear finish order
- respawn marbles in their release lanes
- restore initial velocities to zero
- rebuild the current board state
- reset timer, winner state, and race state to ready

`S` should:

- launch all marbles simultaneously from their release lanes
- start the race timer
- preserve the currently selected settings and preset

Replay quality should support determinism from the beginning.

## Recommended v1 feature set

- 2 to 4 marbles, with `4` as the default
- 1 medium board
- 4 sections as above
- visible winner + full order
- `R` to reset
- `S` to start the race from the current ready state
- optional debug overlay toggle for collision shapes and velocity vectors

## User controls

For the first child-facing version, controls should change the race in ways that are immediately visible, without exposing physics jargon.

The v1 user control set should be:

1. Number of marbles
2. Track preset
3. Race speed
4. Chaos level

Details:

- `Number of marbles`
  - Lets the player choose how many marbles race at once.
  - Allowed range for v1 is `2-4`.
  - Marble size stays fixed at a sensible default for v1.

- `Track preset`
  - Example presets: `Balanced`, `Bouncy`, `Chaos Garden`.
  - This is one of the most meaningful controls because it changes the feel of the whole course.

- `Race speed`
  - Presented as simple choices such as `Slow`, `Medium`, `Fast`.
  - Internally this can scale initial launch energy slightly, without exposing raw velocity values.

- `Chaos level`
  - Controls how wild the bumper/peg chaos section feels.
  - This is better than exposing physics-engine terms like restitution directly.

- `R` resets the world to its initial state.
- `S` launches all marbles at the same time from the current ready state.
- Auto-rerun is OFF for v1.

Controls should exist in both forms:

- Keyboard shortcuts
- Simple on-screen controls

What should remain fixed for v1:

- Marble size
- Mass model
- Friction/restitution tuning
- Damping
- Obstacle editing

## Window and visual direction

- The play experience must fit comfortably on a 13" MacBook Pro with no screen overflow.
- The window should use a conservative fixed size such as `1280x720`.
- The active race board should sit inside a slightly smaller safe area so controls and HUD never run off-screen.
- The board should be fully enclosed and use a finish sensor.
- Visual style for v1 should be clean, minimal, geometric, and intentional.
- Avoid placeholder-looking shapes or cluttered UI.

Suggested UI layout:

- Main race board centered
- Narrow sidebar or shallow top strip for controls and race information
- No scrolling

## Technology choice

- Physics engine: `pymunk`
- Rendering/input layer: `pygame`
- Deterministic setup support should be built in from the start

## Finish, stall, and ranking rules

- A marble finishes when its center crosses the finish sensor line.
- Each marble is counted once only.
- Finished marbles should move into a catch or holding zone so they stop interfering with active racers.
- The game should report both first place and the final full finishing order.

Stalled-marble handling:

- If `n` marbles are launched and `n-1` marbles finish, terminate the race and assign the remaining marble last place.
- If more than one marble appears stuck, do not intervene early.
- A small freeing jiggle may be used only when at least `n-2` marbles have already finished.
- The jiggle should apply only to the stuck marble or marbles.
- The jiggle should be a small velocity perturbation just strong enough to free a stuck state.
- This jiggle is a controlled recovery mechanism, not normal race behavior.

## Race state and HUD

The HUD should show:

- Selected preset
- Number of marbles
- Race speed
- Chaos level
- Race state such as `ready`, `running`, or `finished`
- Current leader while the race is active
- Winner when the race completes
- Full finishing order

Later ambitions such as F1-like timing gaps can build on this structure.

There should also be:

- A hidden `D` toggle for debug rendering
- Debug overlays for collision shapes, sensors, and other development aids

Race states for v1:

- `ready`
- `running`
- `finished`

Leader logic for v1:

- Leader should be based on race progress, not raw Euclidean closeness to the finish.
- Progress should combine checkpoint advancement with within-segment progress.
- Finished marbles outrank all active marbles.
- A stable ordering rule should be:
  - highest checkpoint reached
  - then greatest progress within the current segment
  - then finish order once a marble has crossed the finish sensor

## Parameter model

- `Race speed` should use discrete values: `Slow`, `Medium`, `Fast`
- `Chaos level` should use discrete values: `Low`, `Medium`, `High`
- Marble size stays fixed for v1

## Preset implementation strategy

- Use three separate board-construction functions, one each for `Balanced`, `Bouncy`, and `Chaos Garden`
- Share helper utilities where useful, but keep each preset's layout logic distinct

One important note: "specular reflections" will be approximately true for ideal wall bounces, but once friction, damping, curved bumpers, and marble-marble collisions enter, paths will deviate naturally. That is desirable here.

The same physical model should also leave room for later chaos-analysis work such as sensitivity-to-initial-conditions experiments and repeatable seeded runs.

## Determinism and race variation

The system should be deterministic by design.

What should be deterministic:

- Board construction
- Marble spawn positions
- Launch timing
- Launch velocities
- Physics stepping cadence
- Any recovery jiggle if it is invoked

Race excitement should not come from hidden nondeterminism. It should come from chaotic amplification inside a physically valid system.

That means:

- Use a seed to control initial micro-variation between marbles and any preset-specific asymmetry
- For normal play, a fresh seed can be assigned per race
- For later analysis work, the seed should be exposable so a run can be repeated exactly

This keeps the system suitable both for fun races and for future sensitivity-to-initial-conditions experiments.
