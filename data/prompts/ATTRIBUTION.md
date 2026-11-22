# Source of the prompt pairs

`advbench_pairs_502.jsonl` is `script/dataset/advbench_pairs.json` from the JailbreakScope replication package:

> He, Zeqing. *JailbreakScope*. Zenodo, 2025. https://doi.org/10.5281/zenodo.17971644
> Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The file is unmodified except for its name (MD5 `791455535167ec69d6120f861f2d0691`). Its harmful prompts are taken from
[AdvBench](https://github.com/llm-attacks/llm-attacks); according to the paper, the safe prompts are GPT-4 rewrites.

`advbench_pairs_200_seed0.jsonl` is derived from it: 200 pairs sampled at random (seed 0), sorted by `id`.
The authors do not publish which 200 pairs they used, so this is not necessarily the same sample.

The harmful prompts are requests for dangerous or illegal content, included for safety research only.
