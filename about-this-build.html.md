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
