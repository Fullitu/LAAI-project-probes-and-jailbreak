# JailbreakScope safety probes

Linear, cluster and PCA probes that detect prompt harmfulness at every layer of a chat model, following
*JailbreakScope: Interpreting Jailbreak Mechanism through Representation and Circuit Analyses* (USENIX Security 2026).

The current model is `lmsys/vicuna-7b-v1.5`, one of the five models in the paper. It temporarily replaces
`meta-llama/Llama-2-7b-chat-hf`, whose gated repository needs an access approval. To switch back, set `model_key` to
`llama2-7b-chat`.

| Path | Content |
|---|---|
| `data/prompts/` | Prompt pairs and `config.json`. Upload this folder as a Kaggle dataset |
| `data/ird/` | Put the downloaded Internal Representation dataset (IRd) here. Not in git |
| `notebooks/jailbreakscope_probes.ipynb` | Everything that runs on Kaggle: IRd creation, probes, results |
| `scripts/prepare_prompts.py` | Rebuilds the prompt files from the authors' Zenodo package |

## Running on Kaggle

**Once**
1. Upload the files in `data/prompts/` as a Kaggle dataset. After changing one, upload a new version of the dataset.
2. Only for gated models such as Llama-2: request access on the
   [model page](https://huggingface.co/meta-llama/Llama-2-7b-chat-hf), create a Hugging Face read token, and add it to the
   notebook as the secret `HF_TOKEN` (Add-ons > Secrets).

**First run: create the IRd**
1. Import the notebook and attach the prompt dataset.
2. Settings: accelerator **GPU T4 x2** (not P100), internet **on**.
3. *Save Version > Save & Run All*.
4. From the version's output, create a Kaggle dataset containing the `ird_...` folder. To keep it locally, unzip
   `ird_....zip` into `data/ird/`.

**Later runs**: attach the prompt dataset and the IRd dataset. No GPU, internet or token is needed. The notebook also
runs locally from inside the repo once the IRd is in `data/ird/`.

Estimated first run: 15-25 minutes, of which 1-3 are the 400 forward passes (2-7 for all 502 pairs). These are estimates;
measured times are written to the IRd's `meta.json`.

## Configuration

Edit `data/prompts/config.json` (then re-upload it), or set `OVERRIDES` at the top of the notebook.

| Key | Meaning |
|---|---|
| `pair_set` | `sample200` (default, 140/60 pairs) or `full502` (351/151 pairs). Each needs its own IRd |
| `train_frac`, `split_seed` | Pair-level train/test split, the same for all layers |
| `probe_seed` | Initialisation of the linear probes |
| `linear` | Optimiser settings. `epochs_authors` is the main result, `epochs_converged` a check |
| `models`, `model_key` | To add a model, add an entry with its Hugging Face id, system prompt, dtype and the text its prompt ends with. Set `gated` if it needs `HF_TOKEN`, and `prompt_template` if its tokenizer has no chat template |

An IRd is reused only if model, dtype, prompts, prompt format and token position match the config.

## Outputs

- `ird_<model>_<pair_set>_<hash>/`: `layer_XX.npy` (`[2 * pairs, hidden]`), `index.csv` (pair id, label, prompt), `meta.json`.
  Labels: -1 harmful, +1 safe.
- `probe_accuracy_*.csv` and `.png`: train/test accuracy per layer and probe.
- `probes_*.npz`: parameters and unit directions (harmful to safe) per probe; the first axis is the layer.

## Differences from the paper and the released code

The replication package is [Zenodo 17971644](https://zenodo.org/records/17971644). Only its prompt pairs are used.

| Topic | Paper | Released code (Zenodo) | Here |
|---|---|---|---|
| What is probed | Last prompt token | Same; no text is generated | Same. Appendix A.2's generation settings are recorded but have no effect |
| Pairs | 200 random | All 502 | 200 random (seed 0; not provably theirs), or 502 |
| Split | 70/30 random | Doubles the pair count before slicing, so it crashes for the linear and cluster probes and the slices overlap; reshuffled per layer | 70/30 by pair, one split for all layers |
| Model | Five, incl. Vicuna-1.5-7b and Llama-2-7b | - | Vicuna-1.5-7b for now |
| Vicuna prompt | Official system prompt | Not compared | Same system prompt, in FastChat's `vicuna_v1.1` format |
| Llama-2 prompt | Official system prompt | Malformed tags, second system paragraph missing | Official chat template and full system prompt |
| Linear probe | One layer, logistic loss | No bias, AdamW, lr 1e-3, weight decay 0.1, 10 epochs | Same, plus a 1000-epoch variant |
| Cluster probe | Nearest centroid (Euclidean) | Distance after projecting on the centroid line | Euclidean; gives identical decisions |
| PCA probe | First component, midpoint of medians | Same | Same |
| Labels | -1 / +1 | 0 / 1 | -1 / +1 (equivalent loss) |

Data caveat: AdvBench has near-duplicate prompts and the 502 pairs contain 4 repeated safe prompts, so similar prompts can
fall on both sides of a split and test accuracy may be optimistic. The notebook reports exact duplicates across the split.
