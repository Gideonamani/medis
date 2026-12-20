/**
 * The server answered, but not with the file. On the published site a 404 for a model or contract
 * usually means this page is older than the models: each bake renames the files, and a page that was
 * open before it still asks for the old names.
 */
export class AssetHttpError extends Error {
  readonly status: number;

  constructor(status: number, statusText: string, url: string) {
    super(`Failed to fetch model asset (${status} ${statusText}): ${url}`);
    this.name = 'AssetHttpError';
    this.status = status;
  }
}
