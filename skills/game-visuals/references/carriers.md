# Moving supports and free flight

Measure contact in the frame that carries the actor. Keep world trajectories for mass and acceleration. Use unrounded simulation coordinates, seconds, Y up, a fixed physical scale and a nonrotating world basis. Do not bake camera sway into the rig. A support model can be the action's `kind` or accompany a strike, reaction, reach or gesture as `carrier`. For the latter include its own `reference` and mark a separate `carrier_peak` frame in the beat, even if both peaks coincide.

For horses, [verify the visible shoe, load and release](grounding.md#mounted-movement-in-every-format).

Every mounted action names `mount`, a distinct visible inventory ID for the support. Log the supporting geometry as a surface or prop according to its function. Keep the rider as the actor. Sample both at the support peak. Review the actual contact points and rider silhouette at gameplay speed and from a diagnostic side angle. In the first read record `support` equal to the support kind. Use the same model for a continuous ride across beats and check every seam.

Example of an action with two independent timings.

```json
{
  "id":"cast-in-saddle","kind":"cast","mode":"stroke",
  "reference":"Actor rehearsal, palm opens at the bell.","cue":"Release on the second bell.",
  "carrier":{"kind":"horse","mount":"mare","gait":"trot","seat":"posting",
    "seat_height":0.06,"rise_on":"LH+RF",
    "reference":"Riding rehearsal, rider rises on the left hind diagonal."}
}
```

## Horse

- Lock `gait` walk, trot, canter or gallop and `seat` seated, posting or two-point. Set `seat_height` to the hip midpoint's seated height above the saddle in rider heights. For canter or transverse gallop include `lead` left or right. Only for posting trot specify the raised stance diagonal `rise_on` as LH+RF or RH+LF.
- Use `planted:[false,false]` on the rider. Per row log `mount` with `id`, XYZ `saddle`, two XYZ `stirrup` contacts, four XYZ `hoof` soles and four boolean `planted` flags in left hind, right hind, left fore, right fore order. Track boots against irons and hips against saddle. Require joint absorption. Never parent a rigid rider to a bobbing horse.
- Show a complete level stride between hind touchdowns. Check lateral four-beat walking, paired diagonals in ordinary suspended trot, three-beat canter, or four-beat gallop with the specified lead. Mark peak at a hoof strike or on the raised diagonal for posting. Inspect reins, stirrup leather, mane, spinal motion and rider lag. Collected, gaited, jumping or sloped motion requires its own validated model.

## Flying sword

- Lock `kind:"sword_ride"`, `length`, `width`, positive `gravity`, static `friction` coefficient and `mode` traction or bound. Dimensions describe the usable rectangular contact area. Export its center `deck`, unit `forward`, perpendicular unit `up` and the rider's mass-weighted `com` in world XYZ. Both soles are planted in blade space. Inspect weight shift, heel lift, pitch and banking, including starts and reversals.
- Check that the required tangential load fits friction times the normal load. Bound mode also logs the magic's world acceleration `field` every frame. Annotate its source, point of application and whether it supplies torque. A field explains exceptional motion only if it exists in gameplay. Show the same maneuver without binding as a negative control when it exceeds traction. Check tipping and edge clearance manually. This screen does not solve rigid-body balance or a blade's exact curved shape.

## Car and aircraft

- Lock `kind` car or plane, gravity magnitude `gravity`, `restraint` seat, lap or harness and `role` passenger, driver (car) or pilot (plane). Only operators name the control hand `side`. Set both ground flags false. Export the pelvic seat socket `seat`, orthonormal `forward` and `up`, lap crossing `belt` for both restraints, upper `strap` for harnesses and active grip socket `control` for operators.
- Include a baseline, a change in load or control input, visible response and settling. Resolve gravity minus seat acceleration in seat axes. Speed alone cannot cause a lurch. Braking, cornering and vertical bumps differ. A coordinated level bank can press the rider into the seat with negligible lateral sway. Verify operator grip and arm motion relative to the moving control, pedals, harness tension, head lag and recovery. Check camera stabilization separately. Seated and free-floating cabin shots use different models.

## Zero gravity and local free fall

- Use `kind:"zero_g"` and `mode` coast, push, catch or thrust. Simulate in a local nonrotating free-fall frame over a short interval. Use a stationary rail in that frame for a push or catch. Lock `limb` wrist or foot and `side` for rail contact. An all-free-flight shot needs no invented floor. Record both ground flags false.
- Export XYZ mass center `com`, post-event `velocity` and whole-body angular momentum about that center **per unit mass** as `angular_momentum`. Include gear. On a tick with an external impulse log `impulse` containing its world `point` and measured velocity increment `dv`. Start before the event and capture drift after. The position at each tick precedes that tick's impulse. Use the preceding post-event velocity for the interval. Split multiple forces, ongoing drag, mass loss and external couples into separately supported physics tests.
- Check translation and angular momentum separately. Articulation can reorient the body without moving its mass center or changing total angular momentum. Reject walking in air, unexplained braking, spin produced by a through-center impulse, world-down hair and automatic upright resets. For an orbit, distinguish gravitational free fall from absence of gravity. A rotating habitat, tether or magnetic boots need explicit force and contact models.

[Evidence and sources](motion-sources.md)
