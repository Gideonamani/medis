import { icons } from './icons.ts';

export interface ContextMenuActionHandlers {
  onDetails: () => void;
  onHide: () => void;
  onIsolate: () => void;
  onToggleTranslucent: () => void;
  onFocus: () => void;
  onRestore: () => void;
  onReportIssue: () => void;
  onClose: () => void;
}

/** Hides or shows the viewer's controls from the menu, the way back when taps leave them alone. */
export interface ContextMenuControls {
  hidden: boolean;
  onToggle: () => void;
}

export interface ContextMenuTarget {
  label: string;
  id: string;
  levelLabel: string;
  isTranslucent: boolean;
  hasHiddenOrIsolated: boolean;
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/**
 * Displays a compact floating contextual menu at viewport coordinates (desktop right-click
 * or mobile long-press) with automatic viewport clamping. With no part as target it shows
 * only the controls item (and Restore all when something is hidden).
 */
export class ComponentContextMenu {
  private el: HTMLDivElement | null = null;
  private dismissHandler: ((e: PointerEvent) => void) | null = null;
  /** When a press outside last closed the menu; that press should do nothing else. */
  dismissedAt = 0;

  get isOpen(): boolean {
    return this.el !== null;
  }

  show(
    x: number,
    y: number,
    target: ContextMenuTarget | null,
    handlers: ContextMenuActionHandlers,
    controls?: ContextMenuControls,
    hasHiddenOrIsolated = target?.hasHiddenOrIsolated ?? false
  ): void {
    this.hide();
    window.getSelection?.()?.removeAllRanges();

    const menu = document.createElement('div');
    menu.className = 'context-menu';
    menu.setAttribute('role', 'menu');
    const partItems = target
      ? `
      <div class="context-menu-header">
        <div class="context-menu-title">${escapeHtml(target.label)}</div>
        <div class="context-menu-sub">${escapeHtml(target.levelLabel)} · ${escapeHtml(target.id)}</div>
      </div>
      <button class="context-menu-item" role="menuitem" data-act="details">${icons.book(15)} Details</button>
      <button class="context-menu-item" role="menuitem" data-act="hide">${icons.eyeOff(15)} Hide</button>
      <button class="context-menu-item" role="menuitem" data-act="isolate">${icons.isolate(15)} Isolate</button>
      <button class="context-menu-item" role="menuitem" data-act="translucent">
        ${icons.ghost(15)} ${target.isTranslucent ? 'Make opaque' : 'Make translucent'}
      </button>
      <button class="context-menu-item" role="menuitem" data-act="focus">${icons.focus(15)} Focus (C)</button>`
      : '';
    const restoreItem = hasHiddenOrIsolated
      ? `<button class="context-menu-item" role="menuitem" data-act="restore">${icons.eye(15)} Restore all</button>`
      : '';
    const controlsItem = controls
      ? `<button class="context-menu-item" role="menuitem" data-act="controls">${
          controls.hidden ? `${icons.eye(15)} Show controls` : `${icons.eyeOff(15)} Hide controls`
        }</button>`
      : '';
    const reportItem = target
      ? `<div style="height:1px; background:var(--border); margin:4px 0;"></div>
      <button class="context-menu-item" role="menuitem" data-act="report">${icons.flag(15)} Report an issue…</button>`
      : '';
    menu.innerHTML = `${partItems}${restoreItem}${controlsItem}${reportItem}`;

    const blockNativeSelection = (e: Event) => e.preventDefault();
    menu.addEventListener('contextmenu', blockNativeSelection);
    menu.addEventListener('selectstart', blockNativeSelection);

    document.body.appendChild(menu);

    const rect = menu.getBoundingClientRect();
    const clampedX = Math.max(8, Math.min(x, window.innerWidth - rect.width - 8));
    const clampedY = Math.max(8, Math.min(y, window.innerHeight - rect.height - 8));
    menu.style.left = `${clampedX}px`;
    menu.style.top = `${clampedY}px`;

    menu.addEventListener('click', (e) => {
      const btn = (e.target as HTMLElement).closest<HTMLButtonElement>('[data-act]');
      if (!btn) return;
      const act = btn.dataset.act;
      this.hide();
      if (act === 'details') handlers.onDetails();
      else if (act === 'hide') handlers.onHide();
      else if (act === 'isolate') handlers.onIsolate();
      else if (act === 'translucent') handlers.onToggleTranslucent();
      else if (act === 'focus') handlers.onFocus();
      else if (act === 'restore') handlers.onRestore();
      else if (act === 'report') handlers.onReportIssue();
      else if (act === 'controls') controls?.onToggle();
    });

    this.dismissHandler = (e: PointerEvent) => {
      if (this.el && !this.el.contains(e.target as Node)) {
        this.dismissedAt = performance.now();
        this.hide();
        handlers.onClose();
      }
    };
    setTimeout(() => {
      if (this.dismissHandler) {
        window.addEventListener('pointerdown', this.dismissHandler, true);
      }
    }, 0);

    this.el = menu;
  }

  hide(): void {
    if (this.dismissHandler) {
      window.removeEventListener('pointerdown', this.dismissHandler, true);
      this.dismissHandler = null;
    }
    if (this.el) {
      this.el.remove();
      this.el = null;
    }
  }
}
