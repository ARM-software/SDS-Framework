# Overview

The **Synchronous Data Stream (SDS) Framework** streamlines the development of DSP algorithms, ML models, and Edge AI applications that process periodic data streams, typically fixed-size data blocks captured at regular time intervals. SDS also supports variable-size data blocks and irregular timing required for applications with sensor fusion. These data streams are stored in [SDS data files](https://arm-software.github.io/SDS-Framework/main/theory.html#sds-data-files).

By deploying the [SDS template application](https://arm-software.github.io/SDS-Framework/main/template.html) to hardware, such as an evaluation board or custom product, you can record and play back multiple data streams during application development. This enables real-time capture of sensor, audio, and video inputs alongside algorithm outputs directly on target hardware. Ready-to-use [SDSIO interfaces](https://arm-software.github.io/SDS-Framework/main/sdsio.html) connect to a development host through USB, Ethernet, or RTT, or store data on a memory card in the embedded target.

The SDS template application supports physical hardware and [Fixed Virtual Platforms (FVPs) simulation models](https://arm-software.github.io/SDS-Framework/main/template.html#supported-fvp-targets). Simulation enables cost-effective, automated regression testing on desktops or in cloud-based CI/MLOps pipelines.

![Data capturing and playback in Target System](./SDSIO.png)

Captured data streams simplify many stages of development:

- Validate input data streams or algorithm output data streams.
- Feed data streams to DSP tools (e.g., filter design) or MLOps systems (for training).
- Provide reproducible inputs for simulation and CI environments.

With MLOps integration, SDS enables efficient dataset handling for classification, training, and performance tuning of ML/AI models.

![MLOps Integration](./MLOps.png)

## Features

- Flexible data stream handling for sensor, audio, and video interfaces.
- Multi-stream support with timeslot-based correlation, including sensor-fusion use cases.
- Record real-world target data for analysis and development.
- Replay data on hardware or an [FVP simulation](https://arm-software.github.io/SDS-Framework/main/template.html#supported-fvp-targets) for algorithm validation.
- Correlate multiple streams using their common timeslots.
- Describe structured, variable-length algorithm results such as object detections.
- Add stream-specific or sensor-fusion labels using [SDS data tags](https://arm-software.github.io/SDS-Framework/main/yaml.html#sds-data-tag-files).

The content of SDS data files may be described with an [SDS metadata file](https://arm-software.github.io/SDS-Framework/main/yaml.html#sds-metadata-format) for use cases such as:

- Input for DSP tools (e.g., filter designers).
- Input for ML training, testing, and optimization.
- Offline validation of DSP/ML models.

The SDSIO-Server control interface enables:

- Switch between recording and playback using the same firmware image.
- User flags to configure algorithms or for A/B tests.
- Managed playback data streams for regression tests.

[Host utilities](https://arm-software.github.io/SDS-Framework/main/utilities.html) are provided for recording, playback, data conversion, and verification. The [VS Code CMSIS SDS extension](https://marketplace.visualstudio.com/items?itemName=Arm.cmsis-sds) provides a graphical interface for controlling SDSIO-Server and inspecting correlated data streams.

## Links

- [User documentation](https://arm-software.github.io/SDS-Framework/main/index.html)
- [Examples](https://github.com/Arm-Examples/SDS-Examples)
- [Repository](https://github.com/ARM-software/SDS-Framework)
- [Issues](https://github.com/ARM-software/SDS-Framework/issues)
