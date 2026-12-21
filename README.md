<div align="center">

# AssetOpsBench

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/branding/assetopsbench-logo-dark.svg">
  <img src="docs/branding/assetopsbench-logo-light.svg" alt="AssetOpsBench" width="500">
</picture>

**Build. Evaluate. Advance industrial AI agents.**

[Paper](https://arxiv.org/abs/2506.03828) · [Data](https://huggingface.co/datasets/ibm-research/AssetOpsBench) · [Documentation](docs/README.md) · [Research and community](docs/research-and-community.md)

</div>

## Overview

AssetOpsBench provides industrial tools and a Harbor-native runtime for evaluating AI agents on asset operations. It connects sensor data, failure knowledge, time-series analysis and maintenance workflows through the Model Context Protocol (MCP).

Run agents with MCP tools, collect their trajectories and evaluate outcomes with task-specific verifiers.

## Task Coverage

The published AssetOpsBench benchmark contains **141 expert-curated scenarios**, including **99 single-agent** and **42 multi-agent**, covering industrial data access, sensor–failure reasoning, time-series analysis and maintenance workflows. [Paper release](https://arxiv.org/html/2506.03828v4#S4.SS2) · [Public data](https://huggingface.co/datasets/ibm-research/AssetOpsBench)

<a id="quick-start"></a>

## Running the Benchmark

Use Python 3.12, [uv](https://docs.astral.sh/uv/) and Docker with Compose. Task packages, data and required images are supplied separately; follow the [Harbor setup guide](docs/harbor-runtime.md) for service configuration.

### Install

```sh
git clone https://github.com/ibm-foundation/AssetOpsBench.git
cd AssetOpsBench
uv sync --locked --python 3.12
uv venv .venv-harbor --python 3.12
uv pip install --python .venv-harbor/bin/python -r runtime/requirements-host.txt
```

### Check a reference solution

With a prepared task package and its resources, run its oracle solution to check the environment and verifier:

```sh
.venv-harbor/bin/harbor run \
  -p "/path/to/task" --agent oracle \
  --jobs-dir jobs/oracle
```

### Evaluate an agent and model

Configure the credentials required by your chosen agent and model provider. Replace the task path and model ID below:

```sh
.venv-harbor/bin/harbor run \
  -p "/path/to/task" \
  --agent claude-code \
  --model "anthropic/<model-id>" \
  --jobs-dir jobs/model-run
```

Use another Harbor agent or the [optional Stirrup adapter](agents/stirrup_agent/README.md) as needed. Inspect the job results and report scores with the task release and evaluation protocol. Oracle validation checks the package; separate agent runs measure performance.

For image builds, MCP configuration, file exchange and runtime checks, see the [runtime guide](docs/harbor-runtime.md).

## Documentation

| I want to… | Start here |
| --- | --- |
| Set up services and run tasks | [Harbor runtime guide](docs/harbor-runtime.md) |
| Find MCP tools and configuration | [MCP server reference](docs/mcp-servers.md) |
| Use Stirrup, code execution or large-result spill | [Stirrup adapter](agents/stirrup_agent/README.md) |
| Connect customer MCP services and exchange files | [Service configuration](docs/harbor-runtime.md#configure-services-and-couchdb) · [File sharing](docs/harbor-runtime.md#share-files) |
| Define task verification | [Task verification](docs/harbor-runtime.md#task-verification) |
| Follow a guided industrial-agent lab | [KDD hands-on tutorial](https://shuxinlin.github.io/assetopsbench-kdd-tutorial-2026/) |

<a id="publications"></a>
<a id="research-portfolio"></a>
<a id="a-family-of-industrial-ai-benchmarks"></a>
<a id="open-data-for-industrial-intelligence"></a>
<a id="research-impact-datasets-in-use"></a>
<a id="open-data-new-platforms-independent-reuse"></a>
<a id="one-ecosystem-many-ways-to-contribute"></a>
<a id="from-operational-evidence-to-evaluated-action"></a>

## Research and public resources

| Benchmark | Public resources |
| --- | --- |
| AssetOpsBench | [Paper](https://arxiv.org/abs/2506.03828) · [Data](https://huggingface.co/datasets/ibm-research/AssetOpsBench) |
| FailureSensorIQ | [Paper](https://arxiv.org/abs/2506.03278) · [Data](https://huggingface.co/datasets/ibm-research/FailureSensorIQ) |
| DiagnosticIQ | [Paper](https://arxiv.org/abs/2605.08614) · [Data](https://www.kaggle.com/datasets/devindesilva1710/diagnosticiq-paper-rules) |
| PHMForge | [Paper](https://arxiv.org/abs/2604.01532) · [Data](https://huggingface.co/datasets/ibm-research/PHMForge) · [Harbor adaptation](https://hub.harborframework.com/datasets/phmforge/phmforge) |
| IoTBench / ReActXen | [Paper](https://aclanthology.org/2025.emnlp-industry.24/) · [Code](https://github.com/IBM/ReActXen) |
| IndustryAssetEQA | [Paper](https://aclanthology.org/2026.acl-industry.49/) · [Code and data](https://github.com/IBM/AssetOpsBench/tree/IndustryAssetEQA/IndustryAssetEQA) |

Each release has its own task and evaluation protocol. PHMForge’s Harbor adaptation works from data and has a different setup from its MCP-paper evaluation; compare scores within their stated release and protocol.

The [research and community directory](docs/research-and-community.md) retains the full paper portfolio, public dataset links, tutorials, reuse records and dated project metrics.

<a id="leaderboards"></a>
<a id="competitions"></a>
<a id="ai-competitions"></a>
<a id="events-and-challenges"></a>
<a id="talks--events"></a>
<a id="learn-by-building"></a>
<a id="built-with-the-community"></a>
<a id="university-projects--extensions"></a>
<a id="around-the-community"></a>
<a id="evaluation-science-from-benchmarks-to-deployment-evidence"></a>
<a id="infrastructure-support"></a>
<a id="contributors"></a>
<a id="star-history"></a>

## Community

Explore [leaderboards](docs/research-and-community.md#leaderboards), [competitions](docs/research-and-community.md#competitions), [events](docs/research-and-community.md#events-and-challenges), [evaluation science](docs/research-and-community.md#evaluation-science-from-benchmarks-to-deployment-evidence) and [community projects](docs/university-projects.md).

Visit the [community directory](docs/research-and-community.md#around-the-community) for public coverage and the [contributors](docs/research-and-community.md#contributors) and [infrastructure support](docs/research-and-community.md#infrastructure-support) sections for acknowledgments.

<a id="bring-your-next-industrial-ai-idea"></a>
<a id="call-for-scenario-contribution"></a>

## Contributing

We welcome industrial workflow proposals, reproducible integrations, documentation improvements and bug reports. Start with [the contributing guide](CONTRIBUTING.md) or [open an issue](https://github.com/ibm-foundation/AssetOpsBench/issues).

For scenario ideas, see the [contribution guidance and contacts](docs/research-and-community.md#call-for-scenario-contribution). Keep task packages and datasets separate from runtime pull requests.

## Citation and license

Please cite the [AssetOpsBench paper](https://arxiv.org/abs/2506.03828) when using the published benchmark. Companion datasets and benchmarks have their own citation records, linked above. For published results, record the dataset revision, code version, model and evaluation protocol.

[Apache 2.0 license](LICENSE) · [Documentation index](docs/README.md)
