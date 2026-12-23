> built 2026-12-23 19:27 UTC from 9b1223e (master) · brand 0.1.19. Details: build_info.json

# index.html.md

# brand

A composable pipeline for brand name generation, evaluation, and availability checking.

Not just domain checking — a full brand naming workbench. Generate candidates, score them
on phonetics, linguistics, and sound symbolism, filter by availability across platforms,
and persist every intermediate result for inspection and branching.

To install:

```default
pip install brand
pip install brand[phonetics]   # adds BLICK, epitran, panphon
pip install brand[all]         # everything including AI generation
```

## Quick Start

Evaluate a single name:

```python
import brand

result = brand.evaluate_name("figiri")
print(result["scores"])
# {'syllables': 3, 'stress_pattern': 'unknown', 'spelling_transparency': 0.88,
#  'sound_symbolism': {'profile': 'modern/sharp', ...}, 'novelty': 1.0, ...}
```

## Pipelines

The core abstraction is a **pipeline** — a sequence of Generate, Score, and Filter
stages that progressively enriches, scores, and narrows a set of candidate names.

### Run a pre-configured template

```python
results = brand.run_pipeline("tech_startup", names=["figiri", "lumex", "voxen"])

for candidate in results["candidates"]:
    print(f"{candidate['name']}: {candidate['scores']}")
```

Available templates:

| Template          | Use case                                                         |
|-------------------|------------------------------------------------------------------|
| `quick_screen`    | Fast local-only checks. No network. Screen thousands in seconds. |
| `tech_startup`    | .com + GitHub + full phonolinguistic battery                     |
| `python_package`  | PyPI + GitHub + short name + keyboard distance                   |
| `consumer_global` | Cross-linguistic safety + trademark + .com mandatory             |
| `developer_tool`  | Short (4-6 chars), easy to type, PyPI + npm + GitHub             |
| `ai_ml_product`   | .ai TLD preferred, modern sound profile, high distinctiveness    |
| `consultancy`     | Professional tone, .com mandatory, company registration          |
| `open_source`     | GitHub + PyPI + npm, fun/memorable, less trademark concern       |
| `youtube_channel` | YouTube availability, memorable, pronounceable                   |
| `full_audit`      | Every scorer, every check. Thorough but expensive.               |

### Build a custom pipeline

```python
from brand import Generate, Score, Filter, run_pipeline

results = run_pipeline(
    [
        Generate("cvcvcv_filtered"),
        Score(["syllables", "spelling_transparency", "sound_symbolism", "novelty"]),
        Filter(top_n=500, by="spelling_transparency"),
        Score(["dns_com", "dns_io"]),
        Filter(rules={"dns_com": True}),
        Score(["whois_com"]),
        Filter(rules={"whois_com": True}),
        Score(["github_org"]),
    ]
)

print(f"{len(results['candidates'])} names survived the pipeline")
print(f"Artifacts saved to: {results['project_dir']}")
```

Every run persists intermediate artifacts to disk. You can resume from any stage,
branch from any checkpoint, and inspect what happened at each step.

## Registry

All components are discoverable:

```python
import brand

# See what's available
list(brand.scorers)  # ['syllables', 'phonotactic', 'dns_com', ...]
list(brand.generators)  # ['cvcvcv', 'ai_suggest', 'morpheme_combiner', ...]
brand.list_templates()  # ['tech_startup', 'python_package', ...]

# Inspect a scorer
brand.scorers["dns_com"].cost  # 'cheap'
brand.scorers["dns_com"].requires_network  # True
brand.scorers["whois_com"].latency  # 'slow'
```

### Register a custom scorer

```python
@brand.scorers.register("my_vowel_ratio")
def my_vowel_ratio(name: str) -> float:
    vowels = sum(1 for c in name.lower() if c in "aeiouy")
    return vowels / len(name)


# Now use it in a pipeline
results = brand.run_pipeline(
    [
        Generate("from_list", params={"names": ["alpha", "beta", "omega"]}),
        Score(["my_vowel_ratio", "syllables"]),
    ]
)
```

## Generators

```python
# CVCVCV combinatoric (371k+ candidates)
names = list(brand.generators["cvcvcv"]())

# CVCVCV with few-uniques filter
names = list(brand.generators["cvcvcv_filtered"]())

# Custom CV pattern
names = list(brand.generators["pattern"](pattern="CVCCV"))

# Morpheme combiner (portmanteau-style)
names = list(
    brand.generators["morpheme_combiner"](
        prefixes=["lum", "vox", "syn"],
        suffixes=["ify", "io", "ar"],
    )
)

# AI-assisted (requires 'oa' package)
names = list(brand.generators["ai_suggest"](context="AI data tools"))

# From a file or list
names = list(brand.generators["from_list"](names=["alpha", "beta"]))
```

## Scorers

### Phonetic (local, fast)

- `syllables` — syllable count via CMU dict or vowel heuristic
- `stress_pattern` — stress digits from ARPAbet (trochaic “10” is ideal)
- `phonotactic` — BLICK well-formedness (0 = perfect English phonotactics) [requires `brand[phonetics]`]
- `articulatory_complexity` — place-of-articulation transitions [requires `brand[phonetics]`]
- `sound_symbolism` — front/back vowel and voiceless/voiced ratios mapped to brand archetypes

### Linguistic (local, fast)

- `novelty` — word frequency inverse (1.0 = novel, 0.0 = very common)
- `existing_word` — collision with known English words
- `spelling_transparency` — grapheme-to-phoneme ambiguity score (flat lookup; see `pronunciation_entropy` for a richer alternative)
- `pronunciation_entropy` — positional, context-aware pronunciation ambiguity measured as Shannon entropy in bits. Models how initial Y before a consonant is far more ambiguous than terminal Y, terminal E (silent? schwa?) vs. medial E, open vs. closed syllables, and intervocalic consonant voicing. Supports cross-linguistic mode: `pronunciation_entropy('levole', languages=('en', 'fr'))` merges English and French phoneme distributions, capturing real-world ambiguity for names that must work across language communities. Lower = more unambiguous. See also `pronunciation_entropy_detail()` for per-grapheme breakdowns.
- `substring_hazards` — profanity substring scan

### Linguistic (network)

- `cross_linguistic` — word frequency in 11 languages
- `phonetic_neighbors` — similar-sounding words via Datamuse API

### Visual / Typing

- `letter_balance` — ascender/descender/neutral proportions
- `keyboard_distance` — mean QWERTY distance between consecutive letters
- `name_length` — character count

### Availability (network)

Availability scorers return `True` (available), `False` (taken) or `None` (unknown: the check could not run or got an ambiguous answer). `None` is never treated as available, so `Filter(rules={"dns_com": True})` drops it.

- `dns_com`, `dns_net`, `dns_org`, `dns_io`, `dns_ai`, `dns_co`, `dns_dev`, `dns_app` — domain availability (DNS, then the registry’s RDAP server found in IANA’s bootstrap file, else its WHOIS)
- `rdap_com` — authoritative .com registration check (Verisign RDAP); sees registered domains that have no DNS
- `whois_com` — WHOIS verification (.com)
- `github_org` — GitHub organization
- `pypi` — PyPI project (JSON API)
- `npm` — npm package (registry API)
- `npm_scope` — npm scope `@name` (no user or org by that name)
- `youtube` — YouTube channel

`brand.check_domain("name.fr")` returns the same answer with the pass that decided it and the UTC time of the check, for any TLD with an RDAP server or a WHOIS that python-whois parses (others, such as .es, come back unknown). A name RDAP calls free is also asked of WHOIS, and counted taken when WHOIS shows a record for it, which is how some registries show a blocked name (`confirm_with_whois=False` skips that round; the `dns_*` scorers skip it to stay fast). From the command line:

```default
python -m brand domains name1 name2 --tlds com,app,io,ai,fr,eu
python -m brand domains name1 --json
```

It exits 0 when at least one domain is free, 1 otherwise. It asks registries only (DNS, RDAP, WHOIS), never a registrar’s search page, since searches there can get a name front-run. `free` means not registered, not available at the normal price: registries keep premium and reserved names apart. Keep the check time with the result, because a free name can be registered by someone else within days.

`brand._scorers.availability.domain_sale_status("name.com")` looks at a registered domain’s landing page for parking and for-sale markers, and the listed price when one is shown.

### Company and trademark (network, United States)

- `company_us_states` — no entity with this exact name in the open-data business registries of NY, CO, OR and CT (these include Delaware and other out-of-state companies registered there); extend `STATE_REGISTRIES` to add states; `None` when a registry did not answer and the others have no such name; a name typed as one word (`bluesky`) is not found where the registry splits it (`BLUE SKY LLC`)
- `company_us_sec` — no SEC EDGAR filer with this name (includes Form D filings by funded startups)
- `company_name_us` — OpenCorporates, all US jurisdictions; needs `OPENCORPORATES_API_TOKEN`, else `None`
- `trademark_us` — no live exact USPTO word mark in Nice classes 9, 15, 41, 42 (pass `classes=` to change, `classes=None` for any); `uspto_trademarks(name)` returns the wider set of marks containing the name

Delaware’s and California’s own registries have no open API, so they are covered only through the sources above.

## Name Availability Check (legacy API)

The original availability-checking API still works:

```python
from brand import is_available_as

list(is_available_as)
# ['domain_name', 'github_org', 'npm_package', 'pypi_project', 'youtube_channel']

is_available_as.github_org("thorwhalen")  # False
is_available_as.pypi_project("brand")  # False

from brand import domain_name_is_available

domain_name_is_available("google")  # False
```

They ask the same places as the scorers (and WHOIS, to confirm that a domain is free). When a check gets no answer (offline, throttled), `domain_name_is_available` says so and returns `False`, the `is_available_as` platform checks raise, and `batch_check_available` leaves the name out of both `available` and `not_available` (it stays in `dns_negative`). `check_domain` returns `None` in its `available` field for the same case.

## AI-Assisted Workflows

### Generate names with AI

```python
from brand import ask_ai_to_generate_names

names = ask_ai_to_generate_names("AI-powered data visualization platform")
```

### Analyze names with AI

```python
from brand import ai_analyze_names

analysis = ai_analyze_names(["figiri", "lumex", "datavox"], context="data viz platform")
```

## Claude Code Skills and Agents

When using this project with [Claude Code](https://github.com/anthropics/claude-code),
several skills and agents are available to automate common workflows.

### How to activate

Skills and agents are markdown files that Claude Code reads to guide its behavior.
There are two levels:

- **Project-level** (in `.claude/skills/` and `.claude/agents/` within this repo):
  Automatically available when Claude Code is running inside this project directory.
- **User-level** (in `~/.claude/skills/`): Available globally across all projects.
  To install, copy or symlink the skill directory into `~/.claude/skills/`.

Skill *directories* keep their real files in `skills/` at the repository root, with
a relative symlink in `.claude/skills/`. That way `gh skill` (which skips hidden
directories) and Claude Code (which reads only `.claude/skills/`) both find them,
and the files exist in exactly one place.

Project-level skills are invoked by Claude Code when relevant context is detected.
The user-level `brand-name-report` skill can be invoked explicitly with:

```default
/brand-name-report dynody panapy ilumin --context "AI health tools" --output ~/Downloads/report.md
```

### Project-level skills (`.claude/skills/`)

| Skill                     | What it does                                                            |
|---------------------------|-------------------------------------------------------------------------|
| `brand-evaluate`          | Structured name evaluation combining computed metrics + expert judgment |
| `brand-generate`          | Creative name generation using available generators                     |
| `brand-pipeline-designer` | Interactive pipeline design based on your specific needs                |
| `brand-research`          | Deep cross-linguistic, cultural, and competitive research on a name     |

### Project-level agents (`.claude/agents/`)

| Agent                   | What it does                                               |
|-------------------------|------------------------------------------------------------|
| `brand-scout`           | Autonomous generate-evaluate-recommend cycle               |
| `brand-audit`           | Comprehensive risk/opportunity audit of existing names     |
| `brand-pipeline-runner` | Pipeline execution, monitoring, resumption, and comparison |

### User-level skill (`~/.claude/skills/`)

| Skill               | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                         |
|---------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `brand-name-report` | Full comparative report for a list of candidate names. Computes all metrics (including `pronunciation_entropy` with cross-linguistic mode), launches parallel AI agents for per-name deep-dive analyses, and compiles a formatted markdown report with transposed tables, per-name write-ups, phonetic neighbor analysis, and a per-grapheme entropy appendix. Designed for the final evaluation stage when you have a shortlist of 5-15 candidates. |

The real files live at `skills/brand-name-report/`. On a new machine, install it
either with `gh skill`:

```bash
gh skill install thorwhalen/brand brand-name-report
```

or by symlinking this checkout, which keeps the skill and the repo in step:

```bash
ln -s "$PWD/skills/brand-name-report" ~/.claude/skills/brand-name-report
```


# api.html.md

# API reference

| [`brand`](_autosummary/brand.html.md#module-brand)   | Brand: a composable pipeline for brand name generation, evaluation, and availability checking.   |
|-----------------------------------------------------------------------|--------------------------------------------------------------------------------------------------|


# _autosummary/brand.html.md

# brand

Brand: a composable pipeline for brand name generation, evaluation, and availability checking.

## Quick start

```pycon
>>> import brand
>>> result = brand.evaluate_name('figiri')
>>> result['scores']['syllables']
3
```

Browse available components:

```pycon
>>> list(brand.scorers)
['syllables', 'phonotactic', 'dns_com', ...]
>>> list(brand.generators)
['cvcvcv', 'ai_suggest', ...]
>>> list(brand.templates)
['tech_startup', 'python_package', 'quick_screen', ...]
```

Run a pre-configured pipeline:

```pycon
>>> results = brand.run_pipeline(
...     'tech_startup',
...     names=['figiri', 'lumex', 'voxen'],
... )
```

### Modules

| [`base`](_autosummary/brand.base.html.md#module-brand.base)           | Base functions for brand                                                |
|-----------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`config`](_autosummary/brand.config.html.md#module-brand.config)       | Configuration for the brand package.                                    |
| [`misc`](_autosummary/brand.misc.html.md#module-brand.misc)           | Misc tools                                                              |
| [`pipeline`](_autosummary/brand.pipeline.html.md#module-brand.pipeline)   | Pipeline engine: run, persist, resume, and branch evaluation pipelines. |
| [`registry`](_autosummary/brand.registry.html.md#module-brand.registry)   | Discoverable, extensible component registries for brand.                |
| [`stages`](_autosummary/brand.stages.html.md#module-brand.stages)       | Pipeline stage definitions: Generate, Score, Filter.                    |
| [`templates`](_autosummary/brand.templates.html.md#module-brand.templates) | Pipeline templates — pre-configured pipelines for common use cases.     |
| [`util`](_autosummary/brand.util.html.md#module-brand.util)           | Util functions                                                          |


# _autosummary/brand.base.html.md

# brand.base

Base functions for brand

### Functions

| `add_to_set`(store, key, value)                                                                    |                                                                                   |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`ai_analyze_names`](_autosummary/brand.base.html.md#brand.base.ai_analyze_names)(names[, context, json_output])   | Ask the brand-expert AI to analyze names for a given context.                     |
| `all_cvcvcv`([consonants, vowels])                                                                 |                                                                                   |
| `already_checked_names`([store])                                                                   |                                                                                   |
| [`ask_ai_to_generate_names`](_autosummary/brand.base.html.md#brand.base.ask_ai_to_generate_names)(context)                 | Ask the AI to generate names for a given context.                                 |
| `available_names`([store, key])                                                                    |                                                                                   |
| [`batch_check_available`](_autosummary/brand.base.html.md#brand.base.batch_check_available)(names, \*[, tld, ...])      | Two-pass domain availability check: fast DNS, then the registry (RDAP and WHOIS). |
| [`domain_exists`](_autosummary/brand.base.html.md#brand.base.domain_exists)(domain[, tld])                      | Check if a domain exists (is registered or resolves).                             |
| [`domain_exists_socket`](_autosummary/brand.base.html.md#brand.base.domain_exists_socket)(domain)                      | Check if a domain resolves via DNS lookup.                                        |
| [`domain_exists_whois`](_autosummary/brand.base.html.md#brand.base.domain_exists_whois)(domain)                       | Check if a domain is registered via WHOIS lookup.                                 |
| [`domain_name_is_available`](_autosummary/brand.base.html.md#brand.base.domain_name_is_available)(name[, tld])             | Whether a domain name is free.                                                    |
| [`english_words_gen`](_autosummary/brand.base.html.md#brand.base.english_words_gen)([pattern])                      | Get an iterable of English words.                                                 |
| `ensure_dir`(dirpath)                                                                              |                                                                                   |
| `few_uniques`(w[, max_uniks, max_unik_vowels, ...])                                                |                                                                                   |
| `get_store`([store])                                                                               |                                                                                   |
| `logs_diagnosis`(log_text)                                                                         |                                                                                   |
| [`name_is_available`](_autosummary/brand.base.html.md#brand.base.name_is_available)(name[, tld])                    | Whether a domain name is free.                                                    |
| `not_available_names`([store, key])                                                                |                                                                                   |
| [`process_names`](_autosummary/brand.base.html.md#brand.base.process_names)(names[, store, domain_suffix, ...]) | Check names one by one and keep the answers in *store*, not to ask again.         |
| `status_code_says_it_is_available`(response, \*)                                                   |                                                                                   |
| `template_based_availability_func`(template)                                                       |                                                                                   |
| `try_some_names`([name_generator, store, ...])                                                     |                                                                                   |
| `url_says_it_is_available`(name, name_to_url)                                                      |                                                                                   |
| `url_template_base_availability`(templates)                                                        |                                                                                   |

### Classes

| [`IterableNamespace`](_autosummary/brand.base.html.md#brand.base.IterableNamespace)   |    |
|----------------------------------------------------------------------|----|

### *class* brand.base.IterableNamespace

Bases: [`SimpleNamespace`](https://docs.python.org/3/library/types.html#types.SimpleNamespace)

### brand.base.ai_analyze_names(names, context='', `*`, json_output=False)

Ask the brand-expert AI to analyze names for a given context.

### brand.base.ask_ai_to_generate_names(context)

Ask the AI to generate names for a given context.

### brand.base.batch_check_available(names, `*`, tld='.com', dns_workers=20, whois_workers=5, whois_batch_sleep=1, on_available=None, on_progress=None)

Two-pass domain availability check: fast DNS, then the registry (RDAP and WHOIS).

Pass 1 (fast, parallel): DNS lookup filters out domains that resolve.
Pass 2 (slower, parallel): the registry, on DNS-negative candidates.

* **Parameters:**
  * **names** – Iterable of domain names (without TLD).
  * **tld** – TLD to append (default ‘.com’).
  * **dns_workers** – Number of parallel DNS workers.
  * **whois_workers** – Number of parallel WHOIS workers.
  * **whois_batch_sleep** – Seconds to sleep between WHOIS batches.
  * **on_available** – Optional callback(name) when a name is confirmed available.
  * **on_progress** – Optional callback(phase, checked, total, available_count).
* **Returns:**
  dict with keys ‘available’, ‘not_available’, ‘dns_negative’ (pre-whois).
  A name whose registry gave no answer is in ‘dns_negative’ only.

### brand.base.domain_exists(domain, tld='.com')

Check if a domain exists (is registered or resolves).
Asks DNS first, then the registry (see `check_domain`).
Returns False if the domain is available (unregistered).

* **Parameters:**
  * **domain** – Domain name (e.g., ‘example’, ‘example.com’).
  * **tld** – TLD to append if none provided (default ‘.com’).
* **Returns:**
  True if domain exists (registered or resolves), False if available.
* **Return type:**
  [*bool*](https://docs.python.org/3/builtins/functions.html#bool)
* **Raises:**
  [**ConnectionError**](https://docs.python.org/3/builtins/exceptions.html#ConnectionError) – if neither DNS nor the registry gave an answer.

### Examples

```pycon
>>> domain_exists('google.com')
True
>>> domain_exists('asdfaksdjhfsd2384udifyiwue.org')
False
```

### brand.base.domain_exists_socket(domain)

Check if a domain resolves via DNS lookup.

* **Parameters:**
  **domain** – Domain name (e.g., ‘example.com’).
* **Returns:**
  True if domain resolves, False otherwise.
* **Return type:**
  [*bool*](https://docs.python.org/3/builtins/functions.html#bool)

### brand.base.domain_exists_whois(domain)

Check if a domain is registered via WHOIS lookup.

* **Parameters:**
  **domain** – Domain name (e.g., ‘example.com’).
* **Returns:**
  True if domain is registered, False if likely unregistered or if the
  lookup failed (`check_domain` tells these two apart).
* **Return type:**
  [*bool*](https://docs.python.org/3/builtins/functions.html#bool)

### brand.base.domain_name_is_available(name, tld='.com')

Whether a domain name is free. A check that got no answer is not: it is printed.

```pycon
>>> name_is_available('google.com')
False
>>> name_is_available('asdfaksdjhfsd2384udifyiwue.org')
True
```

### brand.base.english_words_gen(pattern='.\*')

Get an iterable of English words.

You can pre-filter the words using regular expressions.

Note that the dictionary is quite large; larger than the usual “scrabble-allowed”
dictionaries.

Note that you often want to post-filter as well.
You can do so simply by using the `filter` function.

* **Parameters:**
  **pattern** – Regular expression to filter with
* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### TIP
to sort by word length, do `sorted(english_words_gen(..., key=len))`.

### brand.base.name_is_available(name, tld='.com')

Whether a domain name is free. A check that got no answer is not: it is printed.

```pycon
>>> name_is_available('google.com')
False
>>> name_is_available('asdfaksdjhfsd2384udifyiwue.org')
True
```

### brand.base.process_names(names, store='/home/runner/.config/brand/domain_search', domain_suffix='.com', same_line_print=False, available_name_msg='---> Found available name: ', progress_prints=False)

Check names one by one and keep the answers in *store*, not to ask again.

A name whose check got no answer is not kept: the next run asks again.


# _autosummary/brand.config.html.md

# brand.config

Configuration for the brand package.


# _autosummary/brand.misc.html.md

# brand.misc

Misc tools

### Functions

| `github_org_name_available`(name)                   |    |
|-----------------------------------------------------|----|
| `search_for_available_github_org_names`(candidates) |    |


# _autosummary/brand.pipeline.html.md

# brand.pipeline

Pipeline engine: run, persist, resume, and branch evaluation pipelines.

A pipeline is a list of stages (`Generate`, `Score`, `Filter`) that
takes a stream of candidate names and progressively enriches, scores, filters,
and narrows them.

Every run creates a project folder with intermediate artifacts at each stage,
allowing inspection, resumption, and branching.

### Functions

| [`evaluate_name`](_autosummary/brand.pipeline.html.md#brand.pipeline.evaluate_name)(name, \*[, template, scorers])     | Evaluate a single name with a quick scorecard.                     |
|---------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [`list_templates`](_autosummary/brand.pipeline.html.md#brand.pipeline.list_templates)()                                 | List available pipeline template names.                            |
| [`load_template`](_autosummary/brand.pipeline.html.md#brand.pipeline.load_template)(name)                              | Load a pipeline template by name.                                  |
| [`rescore_unknown`](_autosummary/brand.pipeline.html.md#brand.pipeline.rescore_unknown)(project_name, scorer, \*[, ...]) | Re-run *scorer* on the candidates whose persisted score is `None`. |
| [`run_pipeline`](_autosummary/brand.pipeline.html.md#brand.pipeline.run_pipeline)(stages, \*[, names, context, ...])  | Execute a brand evaluation pipeline.                               |

### brand.pipeline.evaluate_name(name, `*`, template=None, scorers=None)

Evaluate a single name with a quick scorecard.

* **Parameters:**
  * **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The candidate brand name.
  * **template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Pipeline template to use. Defaults to `'quick_screen'`.
  * **scorers** ([`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Explicit list of scorer names. Overrides template.
* **Returns:**
  `{'name': str, 'scores': {...}}`
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### Examples

```pycon
>>> result = evaluate_name('figiri')
>>> 'syllables' in result['scores']
True
```

### brand.pipeline.list_templates()

List available pipeline template names.

```pycon
>>> 'quick_screen' in list_templates()
True
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### brand.pipeline.load_template(name)

Load a pipeline template by name.

Searches the built-in templates directory and returns a list of stage
objects.

```pycon
>>> stages = load_template('quick_screen')
>>> len(stages) > 0
True
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### brand.pipeline.rescore_unknown(project_name, scorer, `*`, stage_index=None, pipeline_dir=None, scorer_params=None)

Re-run *scorer* on the candidates whose persisted score is `None`.

Meant for network scorers that were throttled on the first pass.  Updates
the stage’s `results.json` (and `final/` when it holds the same
candidates) in place and returns the number of cells that are now known.
*stage_index* defaults to the last score stage that has the scorer.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### brand.pipeline.run_pipeline(stages, `*`, names=None, context=None, project_name=None, resume_from=None, pipeline_dir=None, on_stage_complete=None)

Execute a brand evaluation pipeline.

* **Parameters:**
  * **stages** ([*list*](https://docs.python.org/3/builtins/stdtypes.html#list) *|* [*str*](https://docs.python.org/3/builtins/stdtypes.html#str)) – A list of stage objects (Generate, Score, Filter), or a template name
    string to load from the templates registry.
  * **names** ([`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Pre-existing candidate names. If provided, skips the Generate stage.
  * **context** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Context string for AI generators and expert synthesis.
  * **project_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Name for the project folder. Auto-generated if not provided.
  * **resume_from** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Stage index to resume from. Loads prior artifacts from disk.
  * **pipeline_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Override the default pipeline storage directory.
  * **on_stage_complete** (*callable* *|* *None*) – Callback `(stage_index, stage_type, n_candidates)` after each stage.
* **Returns:**
  `{'candidates': [...], 'project_dir': str, 'stages_completed': int}`
* **Return type:**
  [*dict*](https://docs.python.org/3/builtins/stdtypes.html#dict)

### Examples

```pycon
>>> from brand.stages import Generate, Score, Filter
>>> results = run_pipeline([
...     Generate('from_list', params={'names': ['alpha', 'beta', 'gamma']}),
...     Score(['syllables', 'name_length']),
... ])
>>> len(results['candidates'])
3
```


# _autosummary/brand.registry.html.md

# brand.registry

Discoverable, extensible component registries for brand.

### Classes

| [`ComponentMeta`](_autosummary/brand.registry.html.md#brand.registry.ComponentMeta)(func, name[, cost, ...])   | Metadata for a registered component.                     |
|-------------------------------------------------------------------------------------------|----------------------------------------------------------|
| [`Registry`](_autosummary/brand.registry.html.md#brand.registry.Registry)(name, \*[, on_duplicate])       | A discoverable, extensible registry of named components. |

### *class* brand.registry.ComponentMeta(func, name, cost='cheap', requires_network=False, latency='fast', parallelizable=True, description='', requires_extras=(), rate_limit=None, max_workers=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Metadata for a registered component.

### *class* brand.registry.Registry(name, `*`, on_duplicate='warn')

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

A discoverable, extensible registry of named components.

Implements `collections.abc.Mapping` so you can iterate, index, and
check membership just like a dict.

### Examples

```pycon
>>> r = Registry('scorers')
>>> @r.register('length')
... def length_scorer(name):
...     return len(name)
>>> list(r)
['length']
>>> r['length']('hello')
5
>>> r['length'].cost
'cheap'
```

#### *property* on_duplicate *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

one of
`"warn"` (default), `"raise"`, `"overwrite"`. Assignable.

```pycon
>>> r = Registry('s')
>>> r.on_duplicate = 'raise'
>>> r.on_duplicate
'raise'
```

* **Type:**
  What registering a different function under a taken name does

#### register(name=None, `*`, cost='cheap', requires_network=False, latency='fast', parallelizable=True, description='', requires_extras=(), rate_limit=None, max_workers=None)

Register a function. Usable as decorator with or without arguments.

### Examples

```pycon
>>> r = Registry('test')
>>> @r.register
... def foo(x): return x
>>> 'foo' in r
True
>>> @r.register('bar', cost='expensive')
... def bar_func(x): return x * 2
>>> r['bar'].cost
'expensive'
```

#### unregister(name)

Remove `name` and return what was registered under it (KeyError if absent).

```pycon
>>> r = Registry('s')
>>> _ = r.register('x')(len)
>>> r.unregister('x').func is len, 'x' in r
(True, False)
```

* **Return type:**
  [`ComponentMeta`](_autosummary/brand.registry.html.md#brand.registry.ComponentMeta)


# _autosummary/brand.stages.html.md

# brand.stages

Pipeline stage definitions: Generate, Score, Filter.

Stages are simple dataclasses that describe *what* to do at each step of a
pipeline.  They are serializable to/from dicts (and therefore JSON) so that
pipeline definitions can be persisted and replayed.

### Functions

| [`stage_from_dict`](_autosummary/brand.stages.html.md#brand.stages.stage_from_dict)(d)       | Deserialize a stage dict into its dataclass.    |
|---------------------------------------------------------------------------|-------------------------------------------------|
| [`stages_from_dicts`](_autosummary/brand.stages.html.md#brand.stages.stages_from_dicts)(dicts) | Deserialize a list of dicts into stage objects. |
| [`stages_to_dicts`](_autosummary/brand.stages.html.md#brand.stages.stages_to_dicts)(stages)  | Serialize a list of stages to a list of dicts.  |

### Classes

| [`Filter`](_autosummary/brand.stages.html.md#brand.stages.Filter)([top_n, top_pct, by, rules])   | Reduce the candidate set based on accumulated scores.   |
|----------------------------------------------------------------------------------------|---------------------------------------------------------|
| [`Generate`](_autosummary/brand.stages.html.md#brand.stages.Generate)(generator[, params])         | Produce candidate names.                                |
| [`Score`](_autosummary/brand.stages.html.md#brand.stages.Score)([scorers])                      | Compute one or more metrics on each candidate name.     |

### *class* brand.stages.Filter(top_n=None, top_pct=None, by=None, rules=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Reduce the candidate set based on accumulated scores.

Exactly one of `top_n`, `top_pct`, or `rules` should be set (or a
combination).  Rules are dicts mapping scorer names to required values:

* `True`/`False` — exact match (good for boolean scorers like availability)
* A number — minimum threshold
* A dict `{"op": ">=", "value": 5}` — comparison

* **Parameters:**
  * **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Keep the top *N* candidates by `by` scorer (or aggregate).
  * **top_pct** ([`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Keep the top *P%* of candidates.
  * **by** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Scorer name to rank by. Defaults to `'aggregate'`.
  * **rules** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – `{scorer_name: required_value}` mapping.

### Examples

```pycon
>>> f = Filter(rules={'dns_com': True})
>>> f.to_dict()
{'type': 'filter', 'rules': {'dns_com': True}}
```

### *class* brand.stages.Generate(generator, params=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Produce candidate names.

* **Parameters:**
  * **generator** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of a registered generator (e.g. `'cvcvcv'`, `'ai_suggest'`).
  * **params** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)) – Keyword arguments forwarded to the generator function.

### Examples

```pycon
>>> g = Generate('cvcvcv', params={'consonants': 'bdfglmnprstvz'})
>>> g.to_dict()
{'type': 'generate', 'generator': 'cvcvcv', 'params': {'consonants': 'bdfglmnprstvz'}}
```

### *class* brand.stages.Score(scorers=list())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Compute one or more metrics on each candidate name.

* **Parameters:**
  **scorers** ([`list`](https://docs.python.org/3/builtins/stdtypes.html#list)) – Each element is either a scorer name (str) or a `(name, params_dict)`
  tuple for scorers that need configuration.

### Examples

```pycon
>>> s = Score(['phonotactic', 'syllables', ('dns', {'tlds': ['.com', '.io']})])
>>> s.to_dict()['type']
'score'
```

### brand.stages.stage_from_dict(d)

Deserialize a stage dict into its dataclass.

```pycon
>>> stage_from_dict({'type': 'generate', 'generator': 'cvcvcv'})
Generate(generator='cvcvcv', params={})
```

### brand.stages.stages_from_dicts(dicts)

Deserialize a list of dicts into stage objects.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### brand.stages.stages_to_dicts(stages)

Serialize a list of stages to a list of dicts.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]


# _autosummary/brand.templates.html.md

# brand.templates

Pipeline templates — pre-configured pipelines for common use cases.


# _autosummary/brand.util.html.md

# brand.util

Util functions

### Functions

| `hms_message`([msg])                                                                          |                                                                                                                                                                                                        |
|-----------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`print_progress`](_autosummary/brand.util.html.md#brand.util.print_progress)(msg[, refresh, display_time]) | input: message, and possibly args (to be placed in the message string, sprintf-style output: Displays the time (HH:MM:SS), and the message use: To be able to track processes (and the time they take) |

### brand.util.print_progress(msg, refresh=None, display_time=True)

input: message, and possibly args (to be placed in the message string, sprintf-style
output: Displays the time (HH:MM:SS), and the message
use: To be able to track processes (and the time they take)


# ai-agents.html.md

# For AI agents

`brand` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `brand-evaluate`

Evaluate, score, or assess one or more candidate brand names by combining the `brand` Python package’s quantitative pipeline (syllables, stress pattern, spelling transparency, sound symbolism, novelty, substring hazards, keyboard distance) with expert synthesis on pronounceability, memorability, emotional valence, sector flexibility, and visual appeal. Use when the user asks to evaluate, score, rate, or assess brand name candidates, or wants a verdict on a shortlist. For a full multi-agent comparative report on 5-15 names, prefer brand-name-report instead.

```bash
gh skill install thorwhalen/brand brand-evaluate --agent claude-code
```

Source: [`skills/brand-evaluate`](https://github.com/thorwhalen/brand/tree/HEAD/skills/brand-evaluate).

### `brand-generate`

Brainstorm, generate, suggest, or create candidate brand names using the `brand` package’s generators (combinatoric CVCVCV/pattern generation, morpheme combination, AI-assisted suggestion) and its quick_screen pipeline to rapidly filter and organize a shortlist by sound profile. Use when the user wants new name ideas rather than an evaluation of names they already have — asks to brainstorm, generate, suggest, or come up with brand/product/ package name candidates.

```bash
gh skill install thorwhalen/brand brand-generate --agent claude-code
```

Source: [`skills/brand-generate`](https://github.com/thorwhalen/brand/tree/HEAD/skills/brand-generate).

### `brand-name-report`

Generate a comprehensive brand name analysis report for a list of candidate names. Computes all available metrics from the brand package, launches parallel AI agents for individual name deep-dives, and compiles a formatted markdown report. Use when the user provides candidate brand names and wants a comparative analysis.

```bash
gh skill install thorwhalen/brand brand-name-report --agent claude-code
```

Source: [`skills/brand-name-report`](https://github.com/thorwhalen/brand/tree/HEAD/skills/brand-name-report).

### `brand-pipeline-designer`

Design a custom brand-name evaluation pipeline with the `brand` package by discovering the user’s needs (purpose, audience, required platform availability, tone, budget, candidate volume) and assembling Generate/Score/ Filter stages from the available generators and scorers, ordered cheap before expensive. Use when the user wants to design a custom pipeline, understand what stages/scorers/generators are available, modify an existing pipeline template, or plan a systematic large-scale name search rather than evaluate or generate names directly.

```bash
gh skill install thorwhalen/brand brand-pipeline-designer --agent claude-code
```

Source: [`skills/brand-pipeline-designer`](https://github.com/thorwhalen/brand/tree/HEAD/skills/brand-pipeline-designer).

### `brand-research`

Deep-dive research on one specific brand name candidate: etymology and morpheme breakdown, phonaesthetics, cross-linguistic safety (meanings and homophone collisions in other languages), competitive landscape (similar existing brands, domain/social-media availability, SEO crowding), cultural and historical context, and strategic brand-architecture assessment. Use when the user wants in-depth research on a specific name beyond the standard evaluation pipeline — cultural context, competitive landscape, etymology, or strategic positioning for one finalist candidate.

```bash
gh skill install thorwhalen/brand brand-research --agent claude-code
```

Source: [`skills/brand-research`](https://github.com/thorwhalen/brand/tree/HEAD/skills/brand-research).

## Subagents

Subagents are Markdown files with a frontmatter (`name`, `description`, `tools`) and a system prompt as the body. Copy one into your project’s `.claude/agents/` (or your agent host’s equivalent) to delegate the task it describes.

### `brand-audit`

Source: [`.claude/agents/brand-audit.md`](https://github.com/thorwhalen/brand/tree/HEAD/.claude/agents/brand-audit.md).

### `brand-pipeline-runner`

Source: [`.claude/agents/brand-pipeline-runner.md`](https://github.com/thorwhalen/brand/tree/HEAD/.claude/agents/brand-pipeline-runner.md).

### `brand-scout`

Source: [`.claude/agents/brand-scout.md`](https://github.com/thorwhalen/brand/tree/HEAD/.claude/agents/brand-scout.md).

## Instruction files

Files agents read before working in this repository.

- [`CLAUDE.md`](https://github.com/thorwhalen/brand/tree/HEAD/CLAUDE.md): read by Claude Code

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/brand/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`brand.md`](https://thorwhalen.github.io/brand/brand.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/brand/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-23 19:27 UTC** from commit 9b1223e on branch master, for **brand 0.1.19** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 9b1223e1ce37fa9cc35cb38c5cd7755b0f7ca5af |
| Branch              | master                                   |
| Tags at this commit | 0.1.19                                   |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/brand      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/brand                                                              |
| Run          | 51418463617                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 7e80587cba825d901b637c23ac43149f71b80c4e (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #26569f                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.1.19, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/brand && cd brand
git checkout 9b1223e1ce37fa9cc35cb38c5cd7755b0f7ca5af
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


