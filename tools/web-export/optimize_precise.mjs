// optimize_model.mjs (vendored, unmodified) with more bits kept in the positions, for a model whose stored meshes are small
// next to where they stand: node optimize_precise.mjs <bits> <in.glb> <out.glb> --report report.json --gzip out.glb.gz
import fs from 'node:fs';
import { optimizeModel } from './optimize_model.mjs';

const [bits, input, output, , reportPath, , gzipPath] = process.argv.slice(2);
const { glb, gzip, report } = await optimizeModel(new Uint8Array(fs.readFileSync(input)), { positionMantissaBits: Number(bits) });
fs.writeFileSync(output, glb);
fs.writeFileSync(gzipPath, gzip);
fs.writeFileSync(reportPath, `${JSON.stringify(report, null, 2)}\n`);
