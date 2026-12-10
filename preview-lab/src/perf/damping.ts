/**
 * OrbitControls damping factor for elapsed time `dtSec` and time constant `tauMs` (issue #29).
 * Clamped to (0, 1]: a factor outside that range makes the damping loop diverge.
 */
export function timeBasedDampingFactor(dtSec: number, tauMs: number): number {
  const dt = Number.isFinite(dtSec) ? Math.min(Math.max(dtSec, 0), 0.1) : 1 / 60;
  const f = 1 - Math.exp((-dt * 1000) / Math.max(tauMs, 1));
  return Math.min(1, Math.max(0.02, f));
}
