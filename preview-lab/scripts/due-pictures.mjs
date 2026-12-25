#!/usr/bin/env node
/** Prints the pictures that capture-home-pictures.mjs would retake, one a line. Needs no installed packages. */
import fs from 'node:fs';
import { duePictures } from './home-picture-recipes.mjs';
import { readFigures } from './ipc-figures.mjs';

const read = (file) => JSON.parse(fs.readFileSync(new URL(`../registry/${file}`, import.meta.url), 'utf8'));
for (const [id] of duePictures(read('home-pictures.json').pictures, read('models.json').models, readFigures())) console.log(id);
