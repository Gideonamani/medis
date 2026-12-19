export default class QRCode {
  constructor(version: number, correction: number);
  addData(value: string): void;
  make(): void;
  modules: boolean[][];
}
