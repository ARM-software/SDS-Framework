# Utilities

<!-- markdownlint-disable MD013 -->
<!-- markdownlint-disable MD036 -->
<!-- markdownlint-disable MD024 -->

The SDS-Framework provides the following utilities as standalone executables
and as Python source files in the `utilities` folder:

- [**SDSIO-Server:**](#sdsio-server) enables recording and playback of SDS data files via USB, socket (TCP/IP) or serial (UART) connection.
- [**SDS-View:**](#sds-view) graphical data viewer for SDS data files.
- [**SDS-Convert:**](#sds-convert) converts SDS data files into CSV, Qeexo V2 CSV, or WAV format.
- [**SDS-Check:**](#sds-check) checks SDS data files for correctness and consistency.

SDSIO-Server, the FVP VSI3 simulation interface, and the VS Code CMSIS SDS
extension are configured using an
[SDSIO configuration file](yaml.md#sdsio-configuration-file-sdsioyml).

## Setup

### Standalone executables

The VS Code CMSIS SDS extension bundles the SDS utilities. No separate
installation or Arm Tools Environment configuration is required when using
the extension.

For CI environments, the standalone utilities are distributed as SDS-Toolbox
through the
[Arm Tools Artifactory](https://artifacts.tools.arm.com/cmsis-sds-toolbox/).
Add the Arm artifact registry and SDS-Toolbox requirement explicitly to the
workspace `vcpkg-configuration.json`:

```json
{
  "registries": [
    {
      "name": "arm",
      "kind": "artifact",
      "location": "https://artifacts.tools.arm.com/vcpkg-registry"
    }
  ],
  "requires": {
    "arm:tools/arm/sds-toolbox": "^3.2.0"
  }
}
```

In a GitHub Actions workflow, use the
[CMSIS Actions vcpkg action](https://github.com/ARM-software/cmsis-actions/tree/main#action-vcpkg)
to install and activate the tools:

```yml
- name: Setup SDS tools
  uses: ARM-software/cmsis-actions/vcpkg@v1
  with:
    config: ./vcpkg-configuration.json
```

The action preserves the activated environment for subsequent workflow steps
and adds `sdsio-server`, `sds-convert`, and `sds-check` to `PATH`; Windows uses
the corresponding `.exe` filenames.

Run a standalone utility directly, for example:

```bash
sds-convert csv -i Gyroscope.0.sds -o Gyroscope.csv -y Gyroscope.sds.yml
```

Python and the packages in `utilities/requirements.txt` are not required when
using the standalone executables. In the command examples below, replace a
source invocation such as `python sds-convert.py` with `sds-convert` when using
an executable.

### Python sources

Perform the following steps to set up the Python environment for running the
utilities from their source files.

- [Install Python](https://www.python.org/downloads/) or verify the version with:

```bash
>python --version
```

- Navigate to the folder `SDS/<version>/utilities` and install the required Python packages with `pip`:

```bash
>cd %CMSIS_PACK_ROOT%/ARM/SDS/3.2.0/utilities
>pip install -r requirements.txt
```

- Add to the system **Path** environment variable the path to the `%CMSIS_PACK_ROOT%/ARM/SDS/3.2.0/utilities` folder.

!!! Note
    - `%CMSIS_PACK_ROOT%` is just a placeholder for the Pack location on your local PC. The **Path** variable must be extended by the absolute path to the `utilities` folder.
    - AI agents and project generators should copy the required Python scripts into a project-local directory.
      They must not use an Pack installation path to a fixed SDS Pack version, as version may change or the pack may not be installed in the CI environment.

### Windows

- On Windows, ensure that the environment variable **PATHEXT** contains the extension `.PY`.

!!! Tip
    - When the **Path** environment variable is configured, you may simply start the utilities by using its name. For example, entering `>sdsio-server` starts the utility.

## Time and frequency handling

Timeslots are integer values that represent time ticks. The following table explains how the utilities convert this values into time.

Utility or mode                  | Frequency behavior
:--------------------------------|:-------------------------------
SDS-View                         | Uses `sample-frequency` when present. Otherwise, it derives the data rate from block timeslots using `tick-frequency`, which defaults to 1000 Hz.
SDS-Convert `csv`                | Converts block timeslots to seconds using `tick-frequency`, which defaults to 1000 Hz. When present, `sample-frequency` identifies temporal records within a block.
SDS-Convert `audio_wav`          | Requires `sample-frequency` and uses it as the WAV sample rate. It does not use `tick-frequency`.
SDS-Convert `video`              | Requires `sample-frequency` and uses it as the video frame rate. It does not use `tick-frequency`.
SDS-Convert `qeexo_v2_csv`       | Currently treats timeslots as milliseconds and assumes a 1000 Hz tick frequency; it does not read `tick-frequency` from metadata.
SDS-Check                        | Uses the `--tick-rate` command-line value when reporting time intervals; the default is 1000 Hz. It does not read an SDS metadata file.
SDSIO-Server                     | Transfers stored timeslot values without converting them to time units.


## SDSIO-Server

The [**SDSIO-Server**](https://github.com/ARM-software/SDS-Framework/tree/main/utilities) utility enables recording and playback of SDS data files via USB, socket (TCP/IP) or serial (UART) connection.
It communicates with the target using a [SDSIO-Client interface](https://github.com/ARM-software/SDS-Framework/tree/main/sds/sdsio/client). Refer to the following sections for using the different client interfaces:

- [USB](sdsio.md#using-usb-interface) for communication via USB using MDK-Middleware.
- [RTT](sdsio.md#using-rtt-interface) for communication via the RTT interface of a debug adapter (J-Link or pyOCD).
- [Network](sdsio.md#using-network-interface) for TCP/IP communication via IoT Socket using MDK-Middleware, LwIP, or CMSIS-Driver WiFi.

SDS data streams are stored in files that use the format `<stream-name>.<label>[.p].sds`. See [Filenames](theory.md#filenames) for details. Their contents are described by a [`<stream-name>.sds.yml` metadata file](yaml.md#sds-metadata-format).

### Usage

- Complete the [setup](#setup) for either a standalone executable or the Python sources.
- Configure via an SDSIO configuration file (`-c *.sdsio.yml`) or specify the interface directly on the command line.
- Terminate the server by pressing `Ctrl+C` or the `X` key in the server application window.

```txt
usage: sdsio-server.py [-h] [-V] [{socket | serial | usb} [interface-opts]] [-c sdsio.yml] [general-opts]

SDSIO-Server: record and playback SDS data stream files over USB, socket, or serial interface.
Configure via *.sdsio.yml file or specify the interface parameters directly on the command line.

options:
  --help, -h                       Show this help message and exit
  --version, -V                    Show program's version number and exit

interface (optional, default: usb; overrides interface specified in *.sdsio.yml):
  {socket | serial | usb}
    socket                         Run SDSIO-Server using socket interface
    serial                         Run SDSIO-Server using serial interface
    usb                            Run SDSIO-Server using USB interface

configuration:
  --control, -c <*.sdsio.yml>      Configure interface, SDS file directories, and playback steps

general-opts:
  --playback, -p <step|"*">        Start SDSIO-Server in playback mode; optionally select a zero-based play step or "*" for all steps
  --exit-after-playback, -x        Terminate when playback is completed
  --no-progress-info, -n           Disable dynamic progress indicator
  --workdir <path>                 Directory for SDS files (overrides *.sdsio.yml setting; default: current directory)
  --mon-port, -m <port>            Monitor control interface port
  --log, -l <file>                 Redirect console output to a log file (typically for CI use)
  --write-flush-records <records>  Force recorded SDS data to disk after this many records (overrides *.sdsio.yml setting; 0 = after every record; default: disabled)
  --verbose, -v                    Enable debug messages
  --high-priority                  Increase process priority when using USB interface (requires elevated privileges)
```

**Console input for SDSIO-Server:**

The SDSIO-Server accepts directly on the console the following keyboard entries:

Key | Action
:--:|:------------------
R/r | Start recording
P/p | Start playback
S/s | Stop recording/playback
T/t | Reset target
Q/q | Query current flags
X/x | Terminate server
A-H | Set user flags 0-7
a-h | Clear user flags 0-7

#### SDSIO Configuration File

It is recommended to use an [SDSIO configuration file (`*.sdsio.yml`)](yaml.md#sdsio-configuration-file-sdsioyml) that configures parameters such as interface, workdir, and playback steps. Command-line options can override parameters in the `*.sdsio.yml` file. It is also possible to use additional [general options](#using-general-options).

Start SDSIO-Server using an SDSIO configuration file:

```bash
python sdsio-server.py -c myproject.sdsio.yml
```

Start SDSIO-Server automatically starting playback of all configured `play:` steps:

```bash
python sdsio-server.py -c sdsio.yml --playback "*"
```

Start SDSIO-Server automatically starting only the first configured `play:` step:

```bash
python sdsio-server.py -c sdsio.yml --playback 0
```

The numeric `--playback` value selects a `play:` step by its number, with `0` selecting the first step.

Start SDSIO-Server and override the `workdir:` node.

```bash
python sdsio-server.py -c myproject.sdsio.yml --workdir ./mytest2
```

#### USB Mode (command line)

```txt
usage: sdsio-server.py usb [-h] [-V] [general-opts]

options:
  --help, -h                       Show this help message and exit
  --version, -V                    Show program's version number and exit
```

**Example:**

```bash
python sdsio-server.py usb --workdir ./work_dir
```

#### Socket Mode (command line)

The socket server can operate in two modes:

- **Listen mode** (default): SDSIO-Server binds to a local IP address and waits for the target device to connect. The listen mode is used with the [Layer: SDSIO-Network](sdsio.md#layer-sdsio_network). This mode requires network configuration.
- **Connect mode** (`--connect`): SDSIO-Server actively connects to the specified IP address. The connect mode is used with the [Layer: SDSIO-RTT](sdsio.md#layer-sdsio_rtt), where the debug adapter (J-Link or pyOCD) exposes RTT data over a local TCP socket. No network configuration is required.

```txt
usage: sdsio-server.py socket [-h] [-V] [--ipaddr <IP> | --netif <Interface>] [--port <TCP Port>] [--connect [<message>]] [--connect-time <ms>] [general-opts]

options:
  --help, -h                       Show this help message and exit
  --version, -V                    Show program's version number and exit

interface-opts (optional):
  --ipaddr <IP>                    Server IP address; cannot be combined with 'netif',
                                   or host IP address in connect mode (default: 127.0.0.1 / localhost)
  --netif <Interface>              Network interface (example: eth0), cannot be combined with '--ipaddr' or '--connect'
  --port <TCP Port>                TCP port number (default: 5050)
  --connect <message>              Connect to existing IP port instead of listening for incoming connections;
                                   optionally send <message> to establish the connection
  --connect-time <ms>              Duration in milliseconds to discard incoming data after the connection is established (default: 50)
```

!!! Note
    - The `--ipaddr` and `--netif` options are mutually exclusive.
    - SDSIO-Server only supports IPv4 addresses.
    - `--connect` requires `--ipaddr` and cannot be combined with `--netif`.

**Examples:**

Start in listen mode with default IP address of the host computer:

```bash
python sdsio-server.py socket --workdir ./work_dir
```

Start in listen mode with a specific interface (for Linux or macOS):

```bash
python sdsio-server.py socket --netif eth0 --workdir ./work_dir
```

Start in `connect` mode using local host (default setting) and message for SEGGER J-Link:

```bash
python sdsio-server.py socket --port 19021 --connect "$$SEGGER_TELNET_ConfigStr=RTTCh;1$$"
```

Start in `connect` mode with a connection to a specific IP address and IP port.

```bash
python sdsio-server.py socket --ipaddr 192.168.0.1 --port 5050 --connect
```

#### Serial Mode (command line)

```txt
usage: sdsio-server.py serial [-h] [-V] --port <Serial Port> [--baudrate <Baudrate>] [--parity <Parity>] [--stopbits <Stop bits>] [--connect-timeout <Timeout>] [general-opts]

options:
  --help, -h                       Show this help message and exit
  --version, -V                    Show program's version number and exit

interface-opts (required):
  --port <Serial Port>             Serial port (required)

interface-opts (optional):
  --baudrate <Baudrate>            Baudrate (default: 115200)
  --parity <Parity>                Parity: none, even, odd, mark, space (default: none)
  --stopbits <Stop bits>           Stop bits: 1, 1.5, 2 (default: 1)
  --connect-timeout <Timeout>      Serial port connection timeout in seconds (default: no timeout)
```

**Example:**

```bash
python sdsio-server.py serial --port COM0 --baudrate 115200 --workdir ./work_dir
```

#### Using general options

Start SDSIO-Server with monitor server waiting on the port `6060`:

```bash
python sdsio-server.py -c sdsio.yml --mon-port 6060
```

Start SDSIO-Server using a user-specified working directory:

```bash
python sdsio-server.py usb --workdir ./data
```

Start SDSIO-Server, forcing SDS file write flushes to disk after each new record:

```bash
python sdsio-server.py usb --write-flush-records 0
```

#### Troubleshooting

The SDSIO-Server uses a local IP port specified by `--mon-port`. If another process already uses that port, SDSIO-Server reports:

```text
Error: Failed to start monitor server on port 6060: <operating-system error>
```

Restart SDSIO-Server with an unused `--mon-port` value and the [VS Code CMSIS SDS extension](https://marketplace.visualstudio.com/items?itemName=Arm.cmsis-sds) to use the same monitor port.

!!! Note
    - For more reliable operation at higher data transfer rates, it is recommended to enable the `--high-priority` general option. This increases the thread priority of the SDSIO-Server process.
    - When using `--high-priority`, elevated privileges are required depending on your operating system:
        - **Windows**: Run the Python script as an administrator.
        - **macOS/Linux**: Execute the script with `sudo` or ensure the user has sufficient permissions.

On **macOS**, the **libusb** system library is required. If not already installed, you can install it with [Homebrew](https://brew.sh/): `>brew install libusb`

On **Linux**, access to USB devices from user space requires a udev rule by default. Create a udev rule file (e.g. `/etc/udev/rules.d/99-sdsio.rules`) with the vendor and product ID of the SDSIO-Client device.

```bash
SUBSYSTEM=="usb", ATTRS{idVendor}=="XXXX", ATTRS{idProduct}=="XXXX", MODE="0666"
```

Then reload rules with `sudo udevadm control --reload && sudo udevadm trigger`.  Use `dmesg` before and after plugging in the device to find the vendor/product IDs.

### Usage in CI Systems

The SDSIO-Server can be used in CI systems. When combined with the [pyOCD Debugger](https://open-cmsis-pack.github.io/cmsis-toolbox/pyOCD-Debugger/) fully automated HIL tests can be configured.

When `sdsio-server` runs with `--playback --exit-after-playback`, playback completion requests CI termination by setting `SDS_FLAG_TERMINATE` in the flags sent to the target. If the target application writes EOT (`0x04`) to standard output retargeted through a pyOCD-managed channel, such as semihosting or RTT stdio, pyOCD can detect it when started with `--eot` and exit. If standard output is retargeted directly to UART, pyOCD does not see that character, so `--eot` will not terminate pyOCD. Keep `--timelimit` as a fallback in case the target application does not reach the termination state or EOT is not routed through pyOCD.

This example contains the relevant steps in a GitHub workflow:

```
      - name: Flash using pyOCD
        working-directory: ./RockPaperScissors/AppKit-E8_USB/out
        run: |
          pyocd load --uid L96807771A --cbuild-run SDS+AppKit-E8-U85.cbuild-run.yml

      - name: Run using pyOCD
        working-directory: ./RockPaperScissors/AppKit-E8_USB/out
        run: |
          nohup pyocd run --uid L96807771A --cbuild-run SDS+AppKit-E8-U85.cbuild-run.yml --timelimit 30 --eot > pyocd.out 2>&1 &

      - name: Start the SDSIO server on the Raspberry Pi
        working-directory: ./RockPaperScissors/AppKit-E8_USB
        run: |
          sleep 2 # Delay to ensure that pyOCD is started
          sdsio-server --control SDS.sdsio.yml --playback --exit-after-playback --no-progress-info | tee sdsio-server.log

      - name: Wait for pyocd to complete
        run: |
          while pgrep pyocd > /dev/null; do
            sleep 1
          done
```

See also: 

- [Setup Self-Hosted GitHub Runner on Raspberry Pi 5](https://github.com/Arm-Examples/.github/blob/main/profile/RPI_GH_Runner.md) explains the configuration of a Linux host system for HIL testing.
- [github.com/Arm-Examples/ModelNova/.github/workflows/Run_RPS_AppKit-E8.yml](https://github.com/Arm-Examples/ModelNova/blob/main/.github/workflows/Run_RPS_AppKit-E8.yml) for a complete CI test workflow.

## SDS-View

!!! Important
    The SDS-View utility is deprecated and will be discontinued. Use the
    [VS Code CMSIS SDS extension](https://marketplace.visualstudio.com/items?itemName=Arm.cmsis-sds)
    to inspect and correlate SDS data streams.

The [**SDS-View**](https://github.com/ARM-software/SDS-Framework/tree/main/utilities) utility generates a time-based plot
from data recorded in SDS files (`<stream-name>.<label>.sds`) using the metadata provided in [`<stream-name>.sds.yml` metadata file](yaml.md#sds-metadata-format).

The horizontal time scale is derived from the number of data points in a recording and `sample-frequency:` provided in the metadata description.
All plots from a single recording are displayed on the same figure (shared vertical scale).

If there are 3 values described in the metadata file, an optional 3D view may be displayed.

!!! Note
    - SDS-View supports `value/type` and `audio` content with a `bit-depth` of `8, 16, or 32`, `channels: 1`, and `format: pcm`, as specified in the [`<stream-name>.sds.yml` metadata file](yaml.md#sds-metadata-format)
    - SDS-View requires all `values` defined in the [`<stream-name>.sds.yml` metadata file](yaml.md#sds-metadata-format) to have the same data type (e.g., float, uint32_t, or uint16_t).
    - A data block with size=0 indicates that an algorithm did not produce any output for the corresponding timeslot, for example when an object detection algorithm detected no objects.

### Usage

- Complete the [setup](#setup) for either a standalone executable or the Python sources.
- Invoke the tool as explained below.

```txt
usage: sds-view.py [-h]
                   -i <sds_file> [<sds_file> ...]
                   -y <yaml_file>
                   [--3D]

View SDS data

options:
  -h, --help                      Show this help message and exit

required:
  -i <sds_file> [<sds_file> ...]  SDS files
  -y <yaml_file>                  YAML metadata file

optional:
  --3D                            Plot 3D view in addition to normal 2D
```

**Example:**

```bash
python sds-view.py -i test/Gyroscope.0.sds -y test/Gyroscope.sds.yml
```

**Example display:**

![Example output](images/SDS-View.png)

## SDS-Convert

The [**SDS-Convert**](https://github.com/ARM-software/SDS-Framework/tree/main/utilities) utility converts SDS files into the
selected output format based on the descriptions provided in the metadata (YAML) files.

The following table summarizes the available conversion modes and supported
stream types:

Mode                                  | Input format  | Output format | Stream type | Direction
:-------------------------------------|:--------------|:--------------|:------------|:---------
[`audio_wav`](#audio-wav)             | SDS           | WAV           | [Audio](yaml.md#audio-data-stream) | SDS export
[`csv`](#csv)                         | SDS           | CSV           | [Value list](yaml.md#value-list-data-stream) | SDS export
[`jsonl`](#jsonl)                     | SDS           | JSON Lines    | [Value list](yaml.md#value-list-data-stream) | SDS export
[`qeexo_v2_csv`](#qeexo-v2-csv)       | SDS or Qeexo V2 CSV | Qeexo V2 CSV or SDS | [Value list](yaml.md#value-list-data-stream) | Bidirectional
[`video`](#video)                     | SDS           | MP4 (H.264)   | [Image](yaml.md#image-data-stream) | SDS export

### Usage

- Complete the [setup](#setup) for either a standalone executable or the Python sources.
- Depending on the required format, use the tool as shown below.

#### Audio WAV

The `audio_wav` mode converts SDS file (`.sds`) containing raw microphone data into a standard RIFF/WAV file (`.wav`) using linear
PCM encoding. The conversion process involves appending a WAV header, generated from parameters specified in the
associated YAML metadata file (`.yml`), to the raw audio data extracted from the SDS file. The metadata defines
essential audio parameters such as channel configuration (mono or stereo), sample rate (frame rate), and sample
width (bit depth).

```txt
usage: sds-convert.py audio_wav [-h]
                                -i <input_file>
                                -o <output_file>
                                -y <yaml_file>

Convert SDS file to WAV audio files

options:
  -h, --help        show this help message and exit

required:
  -i <input_file>   Input file
  -o <output_file>  Output file
  -y <yaml_file>    YAML metadata file
```

!!! Note
    - The tool expects the SDS file to contain strictly audio data; no header markers or custom formatting.
    - A audio block with size=0 is not represented in the output file.

**Example of metadata yml file for mono microphone:**

```yml
sds:
  name: Mono
  description: Mono 16-bit PCM microphone
  sample-frequency: 16000
  content:
    - audio:
        bit-depth: 16
        channels: 1
        format: pcm
```

**Example of metadata yml file for stereo microphone:**

```yml
sds:
  name: Stereo
  description: Stereo 16-bit PCM microphone
  sample-frequency: 44100
  content:
    - audio:
        bit-depth: 16
        channels: 2
        format: pcm
```

**Example:**

```bash
python sds-convert.py audio_wav -i Microphone.0.sds -o microphone.wav -y Microphone.sds.yml
```

#### CSV

The `csv` mode converts SDS file (`.sds`) containing sensor data into a human-readable CSV file (`.csv`).

One SDS data block can contain multiple content records. Their interpretation
depends on `sample-frequency` in the metadata:

- When `sample-frequency` is present, the records are temporal samples. The
  converter writes one CSV row per sample and derives its time within the data
  block from the sample rate.
- When `sample-frequency` is omitted, the records are a result collection, such
  as the objects produced by one inference. All records share the data-block
  timeslot and are written in one CSV row. Repeated value columns use an index
  suffix such as `class_id_0`, `confidence_0`, `class_id_1`, and
  `confidence_1`.

The second form preserves the fact that all results were produced by the same
operation instead of assigning a different timeslot to every record.

For zero-size data blocks, the CSV output preserves the block timeslot and outputs empty value columns.

Timeslots are represented in floating-point format, in seconds. Using the `--normalize` parameter causes
all timeslots in the input file to be offset so that the first timeslot starts at `0`.

Users may specify a time range selection of the input data to be processed using the following parameters:

- `--start-timeslot <timeslot>`: Starting input data timeslot in floating-point format, in seconds.
- `--stop-timeslot <timeslot>` : Stopping input data timeslot in floating-point format, in seconds.

```txt
usage: sds-convert.py csv [-h]
                          -i <input_file>
                          -o <output_file>
                          -y <yaml_file>
                          [--normalize]
                          [--start-timeslot <timeslot>]
                          [--stop-timeslot <timeslot>]

Convert SDS file to CSV file with timeslots and data columns

options:
  -h, --help                     show this help message and exit

required:
  -i <input_file>                Input file
  -o <output_file>               Output file
  -y <yaml_file>                 YAML metadata file

optional:
  --normalize                    Normalize timeslots so they start with 0
  --start-timeslot <timeslot>    Starting input data timeslot, in seconds (default: None)
  --stop-timeslot <timeslot>     Stopping input data timeslot, in seconds (default: None)
```

!!! Notes
    - If `tick-frequency` is not specified in the metadata file, a default value of 1000 Hz is used.
    - The conversion accepts one SDS file and one YAML metadata file.

**Example of metadata yml file for gyroscope:**

```yml
sds:
  name: gyroscope
  description: 3-axis MEMS gyroscope
  sample-frequency: 200
  content:
    - value: wx
      type: float
      unit: dps
    - value: wy
      type: float
      unit: dps
    - value: wz
      type: float
      unit: dps
```

**Example:**

```bash
python sds-convert.py csv -i gyroscope.0.sds -o gyroscope.csv -y gyroscope.sds.yml --normalize --start-timeslot 0.2 --stop-timeslot 0.25
```

**Example of CSV output:**

```csv
timeslot,wx,wy,wz
0.2,146.94631958007812,167.35977172851562,2.0452799797058105
0.205,150.1050567626953,166.7278289794922,7.469879150390625
0.21,153.2267608642578,166.0811004638672,4.335825443267822
0.215,156.3106689453125,165.4196014404297,9.458643913269043
0.22,159.3560028076172,164.743408203125,9.208580017089844
0.225,162.3620147705078,164.05259704589844,8.42113208770752
0.23,165.32797241210938,163.34719848632812,10.561742782592773
0.235,168.2531280517578,162.62728881835938,9.783352851867676
0.24,171.13677978515625,161.8929443359375,8.430854797363281
0.245,173.9781951904297,161.1442108154297,3.2291464805603027
```

#### JSONL

The `jsonl` mode converts SDS file (`.sds`) containing value-list data into a machine-friendly, human-readable JSON Lines file (`.jsonl`).
Each output line contains one JSON object with a `timeslot`, optional `header` and a `content` array.
Value names from the metadata are used as JSON property names. Values with
`dim-x` are represented as arrays, and values with `dim-y` are represented as
arrays of rows. Metadata scale and offset are applied to the decoded values.

One SDS data block can contain multiple content records. Their interpretation
depends on `sample-frequency` in the metadata:

- When `sample-frequency` is present, the records are temporal samples. The
  converter writes one JSON object (line) per sample and derives its time within the data
  block from the sample rate.
- When `sample-frequency` is omitted, the records are a result collection, such
  as the objects produced by one inference. The converter writes one JSON
  object (line) per data block, with all content in the `content` array sharing the
  block timeslot. If the metadata defines a data block header, it is included
  as a `header` array.

For a result collection with no content records, the `content` array is empty.
For zero-size temporal data blocks without a header, the converter generates
empty samples with empty strings as values, using the sample rate and the
interval between blocks.

Timeslots are represented in floating-point format, in seconds. Using the `--normalize` parameter causes
all timeslots in the input file to be offset so that the first timeslot starts at `0`.

Users may specify a time range selection of the input data to be processed using the following parameters:

- `--start-timeslot <timeslot>`: Starting input data timeslot in floating-point format, in seconds (inclusive).
- `--stop-timeslot <timeslot>` : Stopping input data timeslot in floating-point format, in seconds (exclusive).

When `--normalize` is used, the time range is applied to the normalized timeslots.

```txt
usage: sds-convert.py jsonl [-h]
                            -i <input_file>
                            -o <output_file>
                            -y <yaml_file>
                            [--normalize]
                            [--start-timeslot <timeslot>]
                            [--stop-timeslot <timeslot>]

Convert SDS file to JSONL file with timeslots and data columns

options:
  -h, --help                     Show this help message and exit

required:
  -i <input_file>                Input file
  -o <output_file>               Output file
  -y <yaml_file>                 YAML metadata file

optional:
  --normalize                    Normalize timeslots so they start with 0
  --start-timeslot <timeslot>    Starting input data timeslot, in seconds (default: None)
  --stop-timeslot <timeslot>     Stopping input data timeslot, in seconds (default: None)
```

!!! Notes
    - If `tick-frequency` is not specified in the metadata file, a default value of 1000 Hz is used.
    - The conversion accepts one SDS file and one YAML metadata file.

**Example of metadata yml file for gyroscope:**

```yml
sds:
  name: gyroscope
  description: 3-axis MEMS gyroscope
  sample-frequency: 200
  content:
    - value: wx
      type: float
      unit: dps
    - value: wy
      type: float
      unit: dps
    - value: wz
      type: float
      unit: dps
```

**Example:**

```bash
python sds-convert.py jsonl -i gyroscope.0.sds -o gyroscope.jsonl -y gyroscope.sds.yml --normalize --start-timeslot 0.2 --stop-timeslot 0.25
```

**Example of JSONL output:**

```jsonl
{"timeslot": 0.2, "content": [{"wx": 146.94631958007812, "wy": 167.35977172851562, "wz": 2.0452799797058105}]}
{"timeslot": 0.205, "content": [{"wx": 150.1050567626953, "wy": 166.7278289794922, "wz": 7.469879150390625}]}
{"timeslot": 0.21, "content": [{"wx": 153.2267608642578, "wy": 166.0811004638672, "wz": 4.335825443267822}]}
{"timeslot": 0.215, "content": [{"wx": 156.3106689453125, "wy": 165.4196014404297, "wz": 9.458643913269043}]}
{"timeslot": 0.22, "content": [{"wx": 159.3560028076172, "wy": 164.743408203125, "wz": 9.208580017089844}]}
{"timeslot": 0.225, "content": [{"wx": 162.3620147705078, "wy": 164.05259704589844, "wz": 8.42113208770752}]}
{"timeslot": 0.23, "content": [{"wx": 165.32797241210938, "wy": 163.34719848632812, "wz": 10.561742782592773}]}
{"timeslot": 0.235, "content": [{"wx": 168.2531280517578, "wy": 162.62728881835938, "wz": 9.783352851867676}]}
{"timeslot": 0.24, "content": [{"wx": 171.13677978515625, "wy": 161.8929443359375, "wz": 8.430854797363281}]}
{"timeslot": 0.245, "content": [{"wx": 173.9781951904297, "wy": 161.1442108154297, "wz": 3.2291464805603027}]}
```

#### Qeexo V2 CSV

The `qeexo_v2_csv` mode converts between SDS files (`.sds`) containing sensor data and Qeexo V2 CSV files (`.csv`).

Link to [Qeexo V2 CSV format specification](https://docs.qeexo.com/guides/userguides/data-management#2-1-Data-format-specification).

Timeslots are represented in integer format, in milliseconds. Using the `--normalize` parameter causes
all timeslots in the input file to be offset so that the first timeslot starts at `0`.

Users may specify a time range selection of the input data to be processed using the following parameters:

- `--start-timeslot <timeslot>`: Starting input data timeslot in integer format, in milliseconds.
- `--stop-timeslot <timeslot>` : Stopping input data timeslot in integer format, in milliseconds.

By default, the output file will have raw timeslots in integer format, in milliseconds.
The default output timeslot interval is set to `50 ms`.
To override this setting, use the `--interval <ms>` parameter, where `<ms>` is the desired interval in milliseconds.

An optional label can be added to the output by providing a string argument to the `--label <text>` parameter.
This `<text>` will populate the label column in the output file.

```txt
usage: sds-convert.py qeexo_v2_csv [-h]
                                   -i <input_file> [<input_file> ...]
                                   -o <output_file>
                                   [-y <yaml_file> [<yaml_file> ...]]
                                   [--normalize]
                                   [--start-timeslot <timeslot>]
                                   [--stop-timeslot <timeslot>]
                                   [--label 'label']
                                   [--interval <interval>]
                                   [--sds_index <sds_index>]

Convert between SDS and Qeexo AutoML V2 CSV files (supports multiple sensors)

options:
  -h, --help                          show this help message and exit

required:
  -i <input_file> [<input_file> ...]  Input files
  -o <output_file>                    Output file

optional:
  -y <yaml_file> [<yaml_file> ...]    YAML metadata files
  --normalize                         Normalize timeslots so they start with 0
  --start-timeslot <timeslot>         Starting input data timeslot, in ms (default: None)
  --stop-timeslot <timeslot>          Stopping input data timeslot, in ms (default: None)
  --label 'label'                     Qeexo class label for sensor data (default: None)
  --interval <interval>               Qeexo timeslot interval, in ms (default: 50)
  --sds_index <sds_index>             SDS file index to write (default: <sensor>.0.sds)
```

!!! Note
    - The SDS and metadata file pairs must be passed as arguments in the same order to decode the data correctly.
    - Current implementation assumes that the tick frequency is `1000 Hz` and does not use the `tick-frequency` value from the metadata file.

**Example of metadata yml file for accelerometer:**

```yml
sds:
  name: Accelerometer
  description: Accelerometer with 1667Hz sample rate
  sample-frequency: 1667
  content:
    - value: x
      type: int16_t
      scale: 0.000061
      unit: G
    - value: y
      type: int16_t
      scale: 0.000061
      unit: G
    - value: z
      type: int16_t
      scale: 0.000061
      unit: G
```

**Examples:**

Convert **SDS** files to **Qeexo V2 CSV** files:

```bash
python sds-convert.py qeexo_v2_csv -i Gyroscope.0.sds Accelerometer.0.sds -o SensorFusion.csv -y Gyroscope.sds.yaml Accelerometer.sds.yaml --normalize --start-timeslot 200 --stop-timeslot 300
```

Convert **Qeexo V2 CSV** files to **SDS** files:

```bash
python sds-convert.py qeexo_v2_csv -i Accelerometer.csv -o Accelerometer.sds
```

#### Video

The `video` mode converts an SDS file (`.sds`) containing video frames into a standard MP4 (H.264) file (`.mp4`).
Video frame format must be specified in the YAML metadata file (`.yml`), where pixel format,
resolution and frame stride shall be properly specified.

A image block with size=0 has no frame to encode. The converter reports a frame size mismatch and skips that block.
timeslot.

```txt
usage: sds-convert.py video [-h]
                            -i <input_file>
                            -o <output_file>
                            -y <yaml_file>

Convert SDS file to MP4 video file

options:
  -h, --help        show this help message and exit

required:
  -i <input_file>   Input file
  -o <output_file>  Output file
  -y <yaml_file>    YAML metadata file
```

!!! Note
    - The tool expects the SDS file to contain strictly video frames; no header markers or custom formatting.

**Example of metadata yml file for RGB888 video stream:**

```yml
sds:
  name: Video Stream - RGB888
  description: 192 x 192 RGB888 video frames
  sample-frequency: 24
  content:
    - image:
        pixel_format: RGB888
        width: 192
        height: 192
        stride_bytes: 576   # 3 bytes per pixel
```

**Example:**

```bash
python sds-convert.py video -i Camera.0.sds -o Camera.mp4 -y Camera.sds.yml
```

!!! Note
    - [SDS YAML Files - Image data stream](yaml.md#image-data-stream) contains more information about the supported video formats.

## SDS-Check

The [**SDS-Check**](https://github.com/ARM-software/SDS-Framework/tree/main/utilities) utility checks SDS files for correctness and consistency.

A data block with size=0 is a valid record. SDS-Check includes its 8-byte record
header in the file-size consistency check and includes the block in record and
timeslot checks.

The following checks are performed:

- [Size consistency check](#size-consistency-check): Checks that data size of all records matches the size of the SDS file.
- [Timeslot consistency check](#timeslot-consistency-check): Verifies that the timeslots of the records are in ascending order.
- [Jitter check](#jitter-check): Searches for the record with the largest deviation from the average timeslot interval and prints its record number and deviation.
- [Delta time check](#delta-time-check): Checks for the record with the largest timeslot difference compared to the following record.
- [Duplicate timeslot check](#duplicate-timeslot-check): Checks for records with identical timeslots.

### Usage

- Complete the [setup](#setup) for either a standalone executable or the Python sources.
- Invoke the tool as explained below.

```txt
usage: sds-check.py [-h] -i <sds_file> [-t <tick_rate>]

SDS data validation

options:
  -h, --help      Show this help message and exit

required:
  -i <sds_file>   SDS file

optional:
  -t <tick_rate>  Timeslot tick rate in Hz (default: 1000 for 1 ms tick interval)
```

**Example:**

```txt
python sds-check.py -i Accelerometer.0.sds
File Name         : Accelerometer.0.sds
File Size         : 156.020 bytes
Number of Records : 289
Recording Time    : 14 s
Recording Interval: 50 ms
Data Size         : 153.748 bytes
Block Size        : 532 bytes
Data Rate         : 10.640 byte/s
Jitter            : Not detected
Validation passed
```

!!! Note
    The default tick frequency is 1000 Hz.

### Summary Report

After processing the SDS file, the SDS-Check utility prints a summary report with the following information:

- **File Name**         : Name of the SDS file
- **File Size**         : Size of the file in bytes
- **Number of Records** : Total number of records
- **Recording Time**    : Duration of the recording in seconds or milliseconds
- **Recording Interval**: Time interval between records in milliseconds
- **Data Size**         : Total size of the data without record headers in bytes
- **Block Size**        : Data block size, if all data blocks are of the same size
- **Max Block Size**    : Maximum data block size, if different from the average data block size
- **Min Block Size**    : Minimum data block size, if different from the average data block size
- **Avg Block Size**    : Average data block size
- **Data Rate**         : Recorded data rate in bytes per second
- **Max Jitter**        : Maximum deviation from the expected timeslots, if detected (optional)
- **Max Delta Time**    : Largest difference of the neighboring timeslots, if deviating from the recording interval (optional)
- **Duplicate Tslots**  : Number of duplicated timeslots, if found

### Size consistency check

This check processes the SDS data records and calculates the total size of the SDS data.
It is the sum of all data records (header + data). This data size should match the size of
the SDS file. If the sizes do not match, an error such as the one below is printed:

```txt
Error: File size mismatch. Expected 360 bytes, but file contains 363 bytes.
```

### Timeslot consistency check

This check processes the SDS records and ensures that the timeslots recorded in the records
are arranged in ascending order. If the timeslots are not in the ascending order, an error
such as the one below is printed:

```txt
Error: Timeslot not in ascending order in record 23.
```

### Jitter check

This check processes the SDS data records and searches for the maximum deviation of the recorded
timeslots from the expected ones. If a deviation is found, the maximum deviation is
evaluated as **jitter** and, together with the record number, is printed in the summary report.

```txt
File Name         : Gyroscope.0.sds
  :
Max Jitter        : 59 ms, in record 19
Validation passed
```

### Delta time check

This check processes the SDS records and finds the largest difference in timeslots
between two neighboring records, called **Max Delta Time**.

Normally, in SDS files, the delta time and the recording interval are identical, so no information
about the delta time status is printed. If the delta time and the recording interval are not identical,
that is, a difference is detected, the **Max Delta Time** together with the record number is printed
in the summary report.

```txt
File Name         : Temperature.0.sds
  :
Max Delta Time    : 1.050 ms, in record 2
Validation passed
```

This is not an error, but a report of an anomaly. If the time delta is significantly larger than the
sampling interval, for example many times longer, this may indicate that one or more data records are
missing from the SDS file.

### Duplicate timeslot check

This check processes the SDS records to identify duplicated timeslots. This means that the same timeslot
is used in several consecutive data records.

This may indicate that the recording loop in an embedded application is not set up correctly. It is also
possible that duplicate timeslots are caused by unexpected thread delays in the embedded application.

Duplicate timeslots are unusual in typical recording files. If multiple timeslots with the same value
are found in the SDS file, **Duplicate Tslots** will be added to the summary report.

```txt
File Name         : DataInput.0.sds
  :
Duplicate Tslots  : 4, found at record 1
Validation passed
```

This is not an error, but a report of an anomaly. The report contains the number of records with
the same timeslot and the position in the SDS file where the anomaly was detected (record number).

!!! Note
    Only the first occurrence of a duplicate timeslot is reported.
