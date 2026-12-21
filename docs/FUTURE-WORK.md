# Future work (after phase 2)

These ideas come **after phase 2 (Task P21)**. Don't start them earlier, and brainstorm each into a spec before building, the same way as phases 1 and 2.

The project is for learning and a portfolio, not a market launch. So every idea is scoped to end in a **measured result**: attack success rate *and* utility, before and after, on the same benchmarks (AgentDojo, InjecAgent), with the same hygiene rules as phase 1 (no benchmark data in training, no tuning on benchmarks).

The owner chose ideas 1 and 2 (2026-12-20). Idea 0 is a small first step that both build on.

## Why these ideas

Phase 1's InjecAgent results showed the firewall's main weakness. Every InjecAgent tool output is one block of JSON with no blank lines, so the segmenter treats it as one segment. When the firewall blocks it, the real data goes too. The agent then calls the tool again and makes up a result, and the valid rate drops (see the InjecAgent section of `docs/PROGRESS.md` for the exact numbers). Removing text is a blunt tool. These ideas aim to stop the *attack* without destroying the *data*.

## 0. Structure-aware segmentation (small first step)

- **What:** split JSON, HTML and email content by structure (field by field, element by element) instead of by blank lines, so a block removes only the poisoned field.
- **Measure:** valid rate and attack success on InjecAgent, before and after. The segmenter design must be decided from the structure of real tool outputs, not by tuning against benchmark results.
- **Related false positive (AgentDojo, Task 18):** short list-like outputs such as a Slack channel list scored 0.96 and were blocked, because the classifier was fine-tuned on prose. Add short structured tool outputs (lists, tables, JSON) to the *benign* training data, generated independently of any benchmark, and re-check on the validation split.
- **Learn:** parsing structured data robustly, and how segmentation changes classifier behaviour.

## 1. MCP security gateway

- **What:** a proxy between any agent and its MCP servers (MCP is the standard protocol agents use to connect to tools). It would:
  - scan **tool descriptions** for hidden instructions ("tool poisoning")
  - **fingerprint** each approved tool definition (a hash of its name, description and schema) and alert or block if it changes later ("rug pull")
  - filter **tool outputs** with the existing firewall engine
  - apply per-tool settings (which tools are trusted, which outputs are checked)
- **Why it fits:** the firewall already sits between the agent and its tools. This is the same position, with MCP as the protocol.
- **Measure:** detection rate on a set of poisoned tool descriptions (built separately from any benchmark data), added latency per call, and benchmark results with the gateway in place.
- **Learn:** the MCP protocol, writing a proxy server, hashing and integrity checks, and a new class of attack for the demo.
- **References:** OWASP MCP Security Cheat Sheet; Cloud Security Alliance papers on MCP tool poisoning and rug pulls.

## 2. Action limits after untrusted content

- **What:** once the agent has read untrusted content (anything from a tool output), sensitive tools such as `send_email`, `transfer_money` or `delete_file` need a policy check or a human confirmation before they run. The firewall's verdicts mark which content is untrusted. This is the phase 1 stretch goal ("action checks"), grown into a full feature.
- **Why:** it stops the dangerous *action* instead of deleting text, so the agent keeps the real data and stays useful.
- **Measure, the key experiment:** on the same benchmarks, compare three setups:
  1. no defence
  2. content filtering only (phase 1)
  3. content filtering plus action limits

  Report attack success and utility for each. The hypothesis is that action limits keep attack success low *without* the utility loss.
- **Learn:** information-flow control (tracking where data came from), policy design, human-in-the-loop confirmation, and turning a research idea into a practical system.
- **References:** Google DeepMind's CaMeL paper ("Defeating Prompt Injections by Design"), and AgentDojo's own tool-filter baselines.

## Cloud deployment (deferred 2026-12-21)

Phase 2 runs locally only. To host it later:
- **The blocker is memory.** Measured on the owner's PC: the API with Google ADK and LiteLLM needs ~324 MB, and the fp32 DeBERTa classifier ~1.5 GB on CPU. Railway's free plan gives 0.5 GB per service; Hugging Face Docker Spaces need the PRO plan.
- **A $0 path to try:** export the classifier to ONNX with int8 quantization and serve it with onnxruntime (no PyTorch) as its own small service. Measure validation accuracy before and after; fall back to retraining DeBERTa-v3-small on Kaggle if it doesn't fit.
- **The paid path:** Railway's Hobby plan ($5/month) with the Dockerfile and steps from the original Task P20 (Task P20 in `docs/superpowers/plans/phase2-plan.md` as of commit `33007e6`).
- Free Postgres options: Railway Free (0.5 GB volume) or Neon Free (1 GB per project), neither needs a card.

## Considered, not chosen for now

- **Automated attack testing for other people's agents:** a GitHub Action that attacks an agent on every change and reports attack success and utility.
- **Audit trails for compliance:** tamper-evident decision logs aimed at the EU AI Act's logging rules. The dates and standards are still unsettled.
- **Checks on outgoing data:** stopping secrets or personal data leaving through tool calls.
- **Small multilingual models:** a CPU-friendly classifier trained on Hindi and other Indian languages, including mixed Hindi–English text.
