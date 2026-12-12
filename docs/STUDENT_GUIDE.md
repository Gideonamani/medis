# Helping with MEDIS: a guide for students

MEDIS builds detailed 3D models of real aircraft engines so that anyone can study them on a phone: look at every part,
take the engine apart, and see how it works. You can help even if you have never written code.

## Ways to help

| What you have | What to do | Code needed? |
|---|---|---|
| A photo of a real engine or part | Open an **Evidence** issue and attach the photo | No |
| A measurement you took (with a caliper, rule or gauge) | Open an **Evidence** issue with the value, the tool and the part | No |
| A page of a manual or parts catalogue (IPC) that disagrees with the model | Open an **Evidence** issue with the page and figure number | No |
| Something in the 3D viewer that looks wrong | Open a **Model bug** issue with a screenshot | No |
| An idea to change an existing part | Open a **Design change** issue | No, to suggest it |
| A new part you would like to model | Open a **New part** issue first, then build it | Yes, Python |

Open any of these from the repository's **Issues** tab with **New issue**. Each form asks only for what we need.

## Look at the models first

The Preview Lab shows every model in your browser, phone included: <https://gideonamani.github.io/medis/>.
Tap a part to select it, double-tap to hide it, and use the view buttons to look from the front, side or top. The
feedback button in the viewer (its label reads "Report observation or design issue") opens an issue with the model,
the part you selected and a link back to your exact view already filled in.

## How we mark where a number came from

Every dimension in the model says where it came from. When you send us a number, tell us which of these it is:

- **documented**: printed in an official manual, drawing or parts catalogue. Give the document, page and figure.
- **measured**: you measured it on a real part. Give the tool and how many times you measured.
- **derived**: worked out from other known numbers. Show the working.
- **reconstructed**: estimated from photos or drawings that are not to scale.
- **illustrative**: a placeholder so the model looks right until better data exists.
- **unresolved**: we do not know yet. These are the most useful ones to help with.

A measured or documented value replaces a reconstructed or illustrative one, so your photo or measurement can directly
improve the model. The categories are defined in `core/evidence.py`.

## Writing a new part or changing one

You need Python and a GitHub account. Where the repository offers a Codespace (the green **Code** button, then
**Codespaces**), it sets everything up in your browser. On your own computer, follow the toolchain steps in
[`docs/CONTRIBUTING.md`](CONTRIBUTING.md).

1. Open a **New part** or **Design change** issue and say what you will work on, so two people do not build the same
   thing.
2. Fork the repository, make a branch, and build your part next to similar ones (look in `engines/` and `families/`).
3. Give every number in `spec.py` an evidence category and a source, as above.
4. Run `python scripts/ci_checks.py --fast`. It takes under a minute and needs no CAD software.
5. Open a pull request. The template lists the checks to tick. Small pull requests are reviewed fastest.

## Rules that keep the project safe to share

- Never put phone numbers, home addresses or other personal details in files, photos or issues.
- Do not upload manuals or drawings you are not allowed to share. A page and figure number is enough.
- Do not commit large files such as `.step`, `.glb` or `.stl` exports; CI builds those.
- Be kind in reviews. Everyone here is learning.

## Who decides

The repository owner reviews and merges every change. If you are unsure whether an idea fits, open an issue and ask.
