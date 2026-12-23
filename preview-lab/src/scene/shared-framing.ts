/**
 * How much further back (> 1) or closer (< 1) a shared view's camera stands on a viewport of another shape.
 * Both viewports keep the same vertical field of view, so their shorter sides are matched: what filled the
 * sender's shorter side fills the receiver's. Aspects are width / height.
 */
export function sharedFramingScale(senderAspect: number | undefined, receiverAspect: number): number {
  if (!senderAspect || !(senderAspect > 0) || !(receiverAspect > 0)) return 1;
  return Math.min(1, senderAspect) / Math.min(1, receiverAspect);
}
