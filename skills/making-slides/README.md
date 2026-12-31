# making-slides (slide bundle)

The four sub-skills are folders beside this one and use its scripts: `<bundle>` = `realpath <sub-skill>/../making-slides`.
Link all five together.

### Skills
| Skill | What it does | When | Call alone |
|---|---|---|---|
| `making-slides` (top) | Runs a deck end to end: settings → outline → sample → figures → build → review → finish, with human checkpoints H1–H4 and review rounds | "make / revise / fill slides" on any template profile or reference pptx | yes: `/making-slides` |
| `outlining-talks` | Outline and deck.yaml entries, one message per slide, evidence with conditions | first stage, or choosing content for given slides | through the top skill |
| `building-decks` | Template mode (clone a template profile's sample slides, fill placeholders) and reference mode (edit only named slides in the reference's format) | whenever deck.yaml becomes a pptx | through the top skill |
| `drawing-diagrams` | draw.io / Mermaid / SVG figures at slot size, requirements and key elements in `<id>.fig.yaml`, SVG + PNG | new figure or "change this figure" | yes: `/drawing-diagrams` |
| `reviewing-slides` | lint + official validate + render + fresh-eyes visual review + source check + metrics | after any build, or "is this deck good?" | yes: `/reviewing-slides` |

### Hierarchy
```
<company skill, optional: passes its template profile and rules>
└── making-slides
    ├── outlining-talks
    ├── building-decks
    ├── drawing-diagrams        (also standalone)
    └── reviewing-slides        (also standalone)
```

### Folder
```
making-slides/
├── SKILL.md              top skill: settings, stages, version folders, checkpoints, review rounds
├── config.example.yaml   all settings with examples (copy to ~/.config/making-slides/config.yaml)
├── slidekit/             Python: config (lookup order), fill (reference mode), template_build, images, drawio
├── scripts/              CLIs: cfg, build_deck, fill_slides, make_sample_profile, profile_reference,
│                         render_figure, check_figure, lint_pptx, render_deck.sh (+ lo_export_pdf),
│                         import_marp, spec_to_marp, normalize_svg, text_figure, edit_count
├── tests/                pytest on a generated sample profile; portable checks (no listed forbidden words, no machine paths)
(the four sub-skills sit beside it in skills/: outlining-talks, building-decks,
 drawing-diagrams, reviewing-slides; each SKILL.md + reference/)
```

### Settings
Each value: caller's template profile (`--profile` / `MAKING_SLIDES_PROFILE`) → `MAKING_SLIDES_<KEY>`
environment → `config.yaml` or `config.md` in the user config folder (`MAKING_SLIDES_CONFIG_DIR`,
default `~/.config/making-slides/`) → tools on PATH → ask the user (or, headless, report the missing
list). `cfg.py --check` also flags a python without python-pptx, a validator glob that finds nothing,
and keys left at the built-in default. Answers are saved only after the user agrees, with
`cfg.py --save key=value …`, into the user config folder. `cfg.py --show` prints what is used and from where.

### What it needs
`cfg.py --check` finds the settings, the tools below that have a key, and the Python modules but fontTools.
The rest shows only when a script needs it.

| For | Needs |
|---|---|
| every deck | Python with python-pptx, lxml, PyYAML, Pillow, cairosvg; LibreOffice (`tools.soffice`); `pdftoppm` (poppler) |
| the review, and reading a reference deck | the official `pptx` skill of Anthropic (`official_pptx_glob`); `fc-match` (fontconfig) |
| draw.io figures | draw.io desktop (`tools.drawio`); on Linux `xvfb-run` |
| Mermaid figures, SVG from elsewhere | mermaid-cli (`tools.mmdc`), Node with `puppeteer-core`, Chrome (`tools.chrome`) |
| text diagrams | fontTools and the D2Coding font |
| Marp export | Marp CLI (`tools.marp`) |

### Calls
- `/making-slides 이 내용으로 사내 발표 15장 만들어 줘` (template mode, with a profile)
- `/making-slides example.pptx 3–5쪽에 사용 예 넣어 줘` (reference mode)
- `/drawing-diagrams figures/routing.fig.yaml: 서버 A 화살표를 빨간 점선으로` (figure only)
- `/reviewing-slides build/x.pptx 7–10쪽`
