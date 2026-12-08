# SDS-Framework

This documentation explains the usage of the SDS-Framework for developing DSP, ML, or Edge AI algorithms.

## Target Audience

This user's guide assumes basic knowledge about Cortex-M software development. It is written for embedded software developers that work with C/C++ compiler toolchains and utilize microcontroller devices with Cortex-M processors and optional Ethos-U NPUs.

## Manual Chapters

- [**Overview**](overview.md) explains the features of the SDS-Framework and outlines the possibilities.
- [**Theory of Operation**](theory.md) explains data stream recording and playback.
- [**SDS YAML Files**](yaml.md) describes SDS metadata, data tags, and SDSIO configuration files.
- [**SDSIO Interface**](sdsio.md) describes the various I/O interfaces (USB, Socket, RTT, Serial) for connecting to the target.
- [**SDS Template Application**](template.md) explains the usage of the SDS-Framework for algorithm testing.
- [**Utilities**](utilities.md) explains Python based utilities that operate with SDS data files for converting, viewing, recording, and playback.
- [**API Modules**](SDS_API/modules.md) describes the C interface of the SDS functions that may be used in the target system.

## Revision History

Version            | Description
:------------------|:-------------------------
3.2.0              | Adds [data tags](yaml.md#sds-data-tag-files), [class mappings](yaml.md#class-definitions), and [structured variable-length records](yaml.md#data-block-header). The documentation now covers all [SDS YAML files](yaml.md) in a dedicated chapter. This release also includes various improvements and bug fixes.
3.1.0              | The [SDS metadata format](yaml.md#sds-metadata-format) uses clearer field names, such as `sample-frequency:`, and adds the [`audio:` data stream](yaml.md#audio-data-stream).
3.0.0              | [Major rework of the SDS-Framework and SDSIO-Server](https://github.com/ARM-software/SDS-Framework/releases/v3.0.0). A single firmware image enables record/play control and user status exchange (using sdsFlags variable). The Monitor interface connects the SDSIO-Server with the [VS Code CMSIS SDS extension](https://marketplace.visualstudio.com/items?itemName=arm.cmsis-sds), which provides an intuitive user interface.
2.1.0              | [Minor update of the SDS-Framework](https://github.com/ARM-software/SDS-Framework/releases/v2.1.0)
2.0.0              | [Major update of the SDS-Framework](https://github.com/ARM-software/SDS-Framework/releases/v2.0.0)
1.1.0              | [Minor update of the SDS-Framework](https://github.com/ARM-software/SDS-Framework/releases/v1.1.0)
1.0.0              | Initial release of the SDS-Framework
