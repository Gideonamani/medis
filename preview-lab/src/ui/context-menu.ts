import { icons } from './icons.ts';

export interface ContextMenuActionHandlers {
  onDetails: () => void;
  onHide: () => void;
  onIsolate: () => void;
  onToggleTranslucent: () => void;
  onFocus: () => void;
  /** Opens the part's features. Offered only for a part that has a features sheet. */
  onFeatures?: () => void;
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
  /** What tells this target apart: its part number, or how many parts it holds. */
  detail?: string;
  isTranslucent: boolean;
  hasHiddenOrIsolated: boolean;
  /** The part has features to look at: their button sits beside the report flag. */
  hasFeatures?: boolean;
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

const LEVEL_NAMES: Record<string, string> = { part: 'Part', subassembly: 'Assembly', system: 'System' };

function command(act: string, icon: string, caption: string, name = caption, hint = name): string {
  return `<button class="context-menu-item" role="menuitem" data-act="${act}" aria-label="${name}" title="${hint}">${icon}<span>${caption}</span></button>`;
}

/** The name and report flag, then the commands. Restore and controls are added only when they apply. */
function partMarkup(target: ContextMenuTarget): string {
  const level = LEVEL_NAMES[target.levelLabel] ?? 'Part';
  const sub = [level, target.detail].filter(Boolean).join(' · ');
  const fade = target.isTranslucent
    ? command('translucent', icons.ghost(20), 'Solid', 'Make opaque')
    : command('translucent', icons.ghost(20), 'Fade', 'Make translucent');
  return `
    <div class="context-menu-head">
      <div class="context-menu-name">
        <div class="context-menu-title">${escapeHtml(target.label)}</div>
        <div class="context-menu-sub">${escapeHtml(sub)}</div>
      </div>
      ${target.hasFeatures ? `<button class="context-menu-icon" role="menuitem" data-act="features" aria-label="Features" title="Features">${icons.callout(20)}</button>` : ''}
      <button class="context-menu-icon" role="menuitem" data-act="report" aria-label="Report an issue" title="Report an issue">${icons.flag(20)}</button>
    </div>
    <div class="context-menu-row">
      ${command('details', icons.book(20), 'Details')}
      ${command('hide', icons.eyeOff(20), 'Hide', 'Hide', 'Hide (H)')}
      ${command('isolate', icons.isolate(20), 'Isolate', 'Isolate', 'Isolate (I)')}
      ${fade}
      ${command('focus', icons.focus(20), 'Focus', 'Focus', 'Focus (C)')}
    </div>`;
}

/**
 * The menu from a right-click or a long press: two rows for a part, and a small pill over empty
 * space. It sits above a finger, or at a mouse pointer, kept inside the window.
 */
export class ComponentContextMenu {
  private el: HTMLDivElement | null = null;
  private dismissHandler: ((e: PointerEvent) => void) | null = null;
  /** When a press outside last closed the menu; that press should do nothing else. */
  dismissedAt = 0;
  private onClose: (() => void) | null = null;

  get isOpen(): boolean {
    return this.el !== null;
  }

  show(
    x: number,
    y: number,
    target: ContextMenuTarget | null,
    handlers: ContextMenuActionHandlers,
    controls?: ContextMenuControls,
    hasHiddenOrIsolated = target?.hasHiddenOrIsolated ?? false,
    touch = false
  ): void {
    this.hide();
    window.getSelection?.()?.removeAllRanges();

    const menu = document.createElement('div');
    menu.className = target ? 'context-menu' : 'context-menu is-pill';
    menu.setAttribute('role', 'menu');
    // On a part, hiding the controls is not offered: only the way back when they are already hidden.
    const extra = [
      hasHiddenOrIsolated ? command('restore', icons.eye(18), 'Restore all') : '',
      controls?.hidden ? command('controls', icons.eye(18), 'Show controls') : '',
      controls && !controls.hidden && !target ? command('controls', icons.fullscreen(18), 'Hide controls') : '',
    ].join('');
    menu.innerHTML = `${target ? partMarkup(target) : ''}${extra ? `<div class="context-menu-extra">${extra}</div>` : ''}`;

    const blockNativeSelection = (e: Event) => e.preventDefault();
    menu.addEventListener('contextmenu', blockNativeSelection);
    menu.addEventListener('selectstart', blockNativeSelection);

    document.body.appendChild(menu);

    const rect = menu.getBoundingClientRect();
    // A finger covers what is under it, so the menu rises above; with no room there it drops below.
    const left = touch ? x - rect.width / 2 : x;
    const above = y - rect.height - 28;
    const top = touch ? (above >= 8 ? above : y + 36) : y;
    const clampedX = Math.max(8, Math.min(left, window.innerWidth - rect.width - 8));
    const clampedY = Math.max(8, Math.min(top, window.innerHeight - rect.height - 8));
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
      else if (act === 'features') handlers.onFeatures?.();
      else if (act === 'report') handlers.onReportIssue();
      else if (act === 'controls') controls?.onToggle();
      handlers.onClose();
    });

    this.onClose = handlers.onClose;
    this.dismissHandler = (e: PointerEvent) => {
      if (this.el && !this.el.contains(e.target as Node)) {
        this.dismissedAt = performance.now();
        this.dismiss();
      }
    };
    setTimeout(() => {
      if (this.dismissHandler) {
        window.addEventListener('pointerdown', this.dismissHandler, true);
      }
    }, 0);

    this.el = menu;
  }

  /** Closes it as the reader would, by Escape or Back or a press outside. */
  dismiss(): void {
    if (!this.el) return;
    this.hide();
    this.onClose?.();
  }

  /** Takes it away without saying so, where the caller is about to draw the view itself. */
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
