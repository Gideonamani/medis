# Reference register

[`register.json`](register.json) lists every publication, drawing, paper or photo set fetched to design the models in this repository. Each entry answers four questions:

- **Where did it come from?** The publisher, edition, landing page, download address and date retrieved. If the address was never recorded, the entry says so.
- **Why was it fetched?** `purpose` says what the design uses it for: which dimensions, interfaces, part numbers or sequences. `supports` names the engines, powerplants and studies it serves.
- **Is it the same file?** The SHA-256, byte count and page count of the copy consulted.
- **Where is it, and who cites it?** The Drive ID of the copy in `Lycoming TTC/Reference/`, any other copy (`also_at`), and the repository files that cite it (`cited_by`).

A document in the `Reference/` library without an entry here was not fetched for this project, or its purpose was never recorded. Treat it as unverified until it has an entry.

## Adding a document

1. Check the register and the `Reference/` library first. If the document is already there, use it and add your dossier to `cited_by`.
2. Retrieve the applicable edition, preferably from the publisher. Record the landing page and the direct download address. If you use a third-party copy, say so in `provenance`.
3. Compute the SHA-256 and the byte and page counts locally.
4. Upload it to the matching `Reference/` folder: `Lycoming`, `Airframe/<aircraft>`, `Accessory makers` or a new folder named after the publisher. Then read it back by ID and compare its size. In the Drive file's description, write the register `id` and a single line saying what it was fetched for, so anyone browsing Drive can see why it is there.
5. Add the entry, with a `purpose` that names what the design takes from it, and the `supports` targets. A new engine, powerplant or study is added to `targets` first.
6. Cite it from the dossier or `spec.py` by document number and locator, then add that file to `cited_by`.
7. Run `python -m unittest scripts.test_reference_register`. It fails when:
   - an entry has no purpose, source, hash or target
   - an entry's primary copy is outside `Lycoming TTC/Reference/`
   - a cited file no longer exists
   - an engine's `drive_manifest.json` lists a manual the register doesn't know about

## The original copies

The twelve manuals collected before 3 December 2026 are also kept in `Aircraft Reciprocating Engine Manuals/Lycoming_IO-320`, a wider manuals library. That copy and the `Reference/` copy are independent files, and each entry records both IDs. The `Reference/` copies were made by a Drive server-side copy, and their byte counts match. Their hashes are the originals', recorded at download; they have not been recomputed from the copies.
