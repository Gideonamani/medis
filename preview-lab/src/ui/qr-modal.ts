import { shareLink } from '../share-link.ts';
import QRCode from '../vendor/qr.js';

export function qrSvg(url: string): string {
  // URL.href is ASCII. Auto-size at medium correction with four clear modules per edge.
  const code = new QRCode(0, 0);
  code.addData(url);
  code.make();
  const size = code.modules.length + 8;
  const path = code.modules.map((row, y) => row.map((dark, x) =>
    dark ? `M${x + 4} ${y + 4}h1v1h-1z` : '').join('')).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" shape-rendering="crispEdges" role="img" aria-label="View QR code">
    <rect width="100%" height="100%" fill="white"/><path fill="black" d="${path}"/></svg>`;
}

export function showQr(root: HTMLElement, url: string) {
  const dialog = document.createElement('dialog');
  dialog.className = 'v-qr';
  dialog.setAttribute('aria-label', 'Share this view');
  const caption = document.createElement('p');
  caption.className = 'v-qr-caption';
  try {
    dialog.innerHTML = qrSvg(url);
    caption.textContent = 'Scan to open this exact view';
  } catch {
    caption.textContent = 'This view is too large for QR. Copy the link instead.';
  }
  const actions = document.createElement('div');
  actions.className = 'v-qr-actions';
  const copy = document.createElement('button');
  copy.className = 'button-primary';
  copy.textContent = 'Copy link';
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(shareLink(url));
      copy.textContent = 'Copied';
    } catch {
      const field = document.createElement('input');
      field.readOnly = true;
      field.value = url;
      field.setAttribute('aria-label', 'Link to copy');
      copy.replaceWith(field);
      field.select();
    }
  };
  const close = document.createElement('button');
  close.className = 'button-outline';
  close.textContent = 'Close';
  close.onclick = () => dialog.close();
  dialog.onclick = e => {
    if (e.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (e.clientX < box.left || e.clientX > box.right ||
        e.clientY < box.top || e.clientY > box.bottom) dialog.close();
  };
  dialog.onclose = () => dialog.remove();
  actions.append(copy, close);
  dialog.append(caption, actions);
  root.append(dialog);
  dialog.showModal();
}
