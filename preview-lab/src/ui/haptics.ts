/**
 * A buzz for right and wrong. Android browsers have `navigator.vibrate`. iPhones do not, but some
 * versions of iOS tick when a switch is toggled during a touch, so that is tried there.
 */
export function canVibrate(): boolean {
  return typeof navigator !== 'undefined' && typeof navigator.vibrate === 'function';
}

let tick: HTMLLabelElement | null = null;

function toggleSwitch(): void {
  if (!tick?.isConnected) {
    tick = document.createElement('label');
    tick.className = 'haptic-tick';
    tick.setAttribute('aria-hidden', 'true');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.tabIndex = -1;
    input.setAttribute('switch', '');
    tick.append(input);
    document.body.append(tick);
  }
  tick.click();
}

/** One short buzz when right, two when wrong. Call it from a touch. */
export function buzz(right: boolean): void {
  if (canVibrate()) {
    navigator.vibrate(right ? 35 : [45, 70, 45]);
    return;
  }
  toggleSwitch();
  if (!right) window.setTimeout(toggleSwitch, 110);
}
