# Theory of Operation

<!-- markdownlint-disable MD013 -->
<!-- markdownlint-disable MD036 -->
<!-- markdownlint-disable MD060 -->

The SDS Framework enables recording and playback of one or more data streams for an application under development, as shown in the diagram below. With the SDSIO interface, the data streams are connected to SDS data files. The file storage can be either embedded within the system and accessed via a file system, or external (on a host computer) and accessed via a communication interface such as Ethernet or USB.

The DSP or ML algorithms under test operate on blocks and are executed periodically. This documentation uses the term **Data Block** to refer to a block of input or output data that is processed in one step by a DSP or ML compute node.

![SDSIO Interface for Player and Recorder](images/SDS-InOut.png)

Using the SDS Stream Interface functions (`sds.c/h`), the data stream under development may read and write as shown above. The Stream Interface functions store data streams in a circular buffer (`sds_buffer.c/h`). This circular buffer is the I/O queue for the SDSIO-Client (`sdsio_x.c/h`).

![Implementation Files of SDS](images/Theory_of_Operation.png)

## Usage

The following diagram shows the usage of the SDS Stream Interface functions (executed in `sdsThread`).  The `sdsControlThread` controls the overall execution. `AlgorithmThread` is the thread that executes Signal Conditioning (SC) and the ML Model.

When `AlgorithmThread` starts, it first calls the `InitInputData` function, which initializes the input interfaces
(camera, microphone or sensor interfaces). It then calls `InitAlgorithm`, which is responsible for initializing the ML algorithm.

After initialization, `AlgorithmThread` enters a loop in which it repeatedly calls `GetInputData`. This function provides a block of input data
used for a single inference. The inference itself is executed by the `ExecuteAlgorithm` function.

Two additional functions are also provided:

- `DiscardInputData`: used during playback to discard incoming live input data, since the actual input is read from the SDS file.
- `ResetAlgorithm`: called before each playback run to reset internal states, memory buffers, and results from previous inferences,
  ensuring a clean start for the new playback session.

```mermaid
sequenceDiagram
    participant sdsControlThread
    participant sdsThread
    participant AlgorithmThread
    Note over sdsControlThread: sdsInit
    activate sdsThread
    Note over sdsControlThread: Open data streams
    Note over sdsThread: Read content for<br/>'play' data streams
    activate AlgorithmThread
    loop periodic
        Note over AlgorithmThread: GetInputData<br/>(physical input or sdsRead)
        Note over AlgorithmThread: Execute algorithm
        Note over AlgorithmThread: sdsWrite data streams
        Note over sdsThread: Read/write data streams.
    end
    sdsControlThread-->>AlgorithmThread: Stop Algorithm
    AlgorithmThread-->>sdsControlThread: Stopped
    Note over sdsControlThread: Close data streams
    Note over sdsThread: Flush and close<br/> data streams
```

## SDS Data Files

Each data stream is stored in a separate SDS data file. In the diagram below `SCinput.0.sds` is the input to Signal Conditioning, `SCoutput.0.sds` is the output of Signal Conditioning, and `MLoutput.0.sds` is the output of the ML Model. Each execution of the algorithm is represented by a data block with a `timeslot`. The `timeslot` allows correlating blocks from different streams.

All data blocks of one algorithm execution have the same timeslot value as shown below:

![SDS Files](images/SDS-Files.png)

- Each call to the function `sdsWrite` writes one complete data block.
- Each call to the function `sdsRead` reads one complete data block.

### File Format

Each SDS file contains a sequence of variable-size data blocks. Every data block has the following information:

1. **timeslot**: data block timeslot measured at the `tick-frequency` rate (32-bit unsigned integer, little endian).
2. **block size**: number of bytes in the following data block (32-bit unsigned integer, little endian).
3. **data block**: SDS stream content (little endian, no padding) as described by the corresponding `*.sds.yml` [metadata file](#sds-metadata-format).

This structure supports recording and playback of multiple data streams that may have jitter. The timeslot information allows correlating data blocks from different data streams and enables sensor fusion applications where multiple data streams are combined as training input to one machine learning algorithm.

### Filenames

SDS data streams are stored in `*.sds` files with the following naming convention:

```txt
<stream-name>.<label>[.p].sds
```

The `.p` is added when the SDS data stream is recorded during playback.

The `sdsOpen` function takes `<stream-name>` for the stream and the opening mode as input parameters.
Opening a stream in `sdsModeRead` mode is used for playback and opening a stream in `sdsModeWrite` is used for recording.

The [`SDSIO-Server`](utilities.md#sdsio-server) adds `.<label>[.p].sds` to compose a filename as explained below:

**Recording:**

`<label>` is a sequential number starting at 0. The number is incremented until no file exists with the corresponding name, at which point a new file is created.

Each subsequent recording session uses the next `<label>` number in the sequence. If a file with the selected name already exists, it is preserved by renaming it with a `.bak` extension before a new file is created with the original name.

**Playback:**

When a [`*.sdsio.yml` control file](utilities.md#sdsio-control-file-sdsioyml) is used and contains a [`play:`](utilities.md#play) node, the `<label>` is specified in the corresponding [`step:`](utilities.md#play).

When `*.sdsio.yml` control file is not used, the `<label>` is a sequential number starting at 0. If the corresponding file does not exist, the open operation fails.

!!! Note
    - Files recorded during playback include an additional `.p` before the `.sds` extension to
      distinguish them from originally recorded files (e.g., `ML_Out.0.p.sds`).
    - If a recording filename already exists, any existing `.bak` file with the same name is deleted,
      the current file is renamed by appending `.bak`.

### Timeslot

The timeslot is a 32-bit unsigned value and is used for:

- Alignment of different data streams that have the same timeslot value.
- Order of the SDS data files captured during execution.
- Combining multiple SDS file records with the same timeslot value.

The same timeslot connects different SDS file data blocks. It is useful to
use the same timeslot for the recording of data blocks in different data streams for one iteration of a DSP or ML algorithm.
In most cases the granularity of an RTOS tick (typically 1ms) is a good choice for a timeslot resolution.

### Classes

An integer value may represent an index into a set of class labels, for example
the result of an image classifier or keyword-spotting model. SDS metadata can
define a named class that maps the stored integer indices to human-readable
labels. Class names are global within an SDS project so that stream metadata and
data tags can refer to the same class.

The stored SDS data contains the integer index and is not changed by the class
definition. A viewer may show both representations, for example `2 (car)`.
Class mappings may contain negative or sparse indices. If an index is not in the
mapping, the stored value remains valid and a viewer displays `?` in place of a
label.

Every definition with the same class name in an SDS project must contain the
same index-to-label mapping. This permits values from different streams and
labels from `*.sds-tag.yml` files to be aligned by their global class name.

For example, the following class maps three stored object indices to their
labels:

```yml
classes:
  - class: object
    values:
      0: person
      1: bicycle
      2: car
```

## SDS Metadata Format

The content of each data stream may be described in an SDS metadata file in [YAML format](https://en.wikipedia.org/wiki/YAML) that is created by the user. Data conversion utilities and data viewers use this metadata to interpret the binary stream content. For example, a data stream named `sensorX` (stored in files `sensorX.0.sds`, `sensorX.1.sds`, ...) can be described with a corresponding metadata file `sensorX.sds.yml` as shown below.

![SDS Metadata Format](./images/SDS-Metainfo.png "SDS Metadata Format")

The following section defines the YAML format of this metadata file. The file [`schema/sds.schema.json`](https://github.com/ARM-software/SDS-Framework/blob/main/schema/sds.schema.json) is a schema description of the SDS metadata format.

`sds:`                                |          | Description
:-------------------------------------|:--------:|:-------------------------------
&nbsp;&nbsp;&nbsp; `name:`            | Required | Name of the Synchronous Data Stream
&nbsp;&nbsp;&nbsp; `description:`     | Optional | Additional descriptive text
&nbsp;&nbsp;&nbsp; `block-frequency:` | Optional | Frequency in Hz (interval) of data blocks within a data stream (see note)
&nbsp;&nbsp;&nbsp; `sample-frequency:`| Optional | Frequency in Hz (sample rate) of samples within a data block (see note)
&nbsp;&nbsp;&nbsp; `tick-frequency:`  | Optional | Tick frequency in Hz of the timeslot value; default: 1000 Hz
&nbsp;&nbsp;&nbsp; `classes:`         | Optional | Non-empty list of named [class definitions](#class-definitions)
&nbsp;&nbsp;&nbsp; `header:`          | Optional | Non-empty list of values stored once at the beginning of each value-list data block
&nbsp;&nbsp;&nbsp; `content:`         | Required | List of stream-content entries (see below)

!!! Note
    - `block-frequency:` is optional as it can be derived from the timeslot value in combination with `tick-frequency:`.
    - `sample-frequency:` is required when a data block contains a temporal sequence sampled at a fixed rate. Omit it when all records share the block timeslot.
    - SDS v3.0 used `frequency:` to indicate a sample rate. In SDS v3.1 this is renamed to `sample-frequency:` to clarify the information.

The picture below shows how `sample-frequency:` and `block-frequency:` are applied. When data streams from different sources are combined, data blocks may vary in size.

![Data Block Size and Sample Frequency](./images/SDS-Metainfo2.png "Data Block Size and Sample Frequency")

The optional [`header:`](#data-block-header) list describes values stored once at the beginning of a value-list data block. The `content:` list describes the binary layout following this optional header. Depending on the stream type, `content:` uses these nodes:

- [`value:`](#value-list-data-stream) list entries to describe discrete values, such as sensor channels or algorithm outputs. A data block can contain multiple samples, so the content size after any header is a multiple of the sample size. Without a `header:`, a `block size` of 0 indicates that no sample is available in that timeslot.
- [`audio:`](#audio-data-stream) entry to describe audio channel parameters.
- [`image:`](#image-data-stream) entry to describe a camera stream with frame layout parameters.

### Supported data types

The `type:` node used by `header:` and value-list `content:` entries supports the following C data types. All multi-byte values use little-endian byte order.

Type       | Size    | Description
:----------|:-------:|:-------------------------------
`int8_t`   | 1 byte  | Signed 8-bit integer
`uint8_t`  | 1 byte  | Unsigned 8-bit integer
`int16_t`  | 2 bytes | Signed 16-bit integer
`uint16_t` | 2 bytes | Unsigned 16-bit integer
`int32_t`  | 4 bytes | Signed 32-bit integer
`uint32_t` | 4 bytes | Unsigned 32-bit integer
`float`    | 4 bytes | IEEE 754 single-precision floating-point value
`double`   | 8 bytes | IEEE 754 double-precision floating-point value

Other C data types, implementation-defined types such as `int`, and bit-field notation such as `uint32_t:1` are not supported. Boolean values must be stored using one of the supported integer types with an application-defined representation.

### Class definitions

The optional `classes:` list defines mappings from stored integer indices to
human-readable labels:

`classes:`                            |          | Description
:-------------------------------------|:--------:|:-------------------------------
`- class:`                            | Required | Global [class name](#classes)
&nbsp;&nbsp;&nbsp; `values:`          | Required | Non-empty mapping of integer indices to string labels

Each index in `values:` must be unique within the class. Labels need not be
unique because several stored indices may have the same meaning. Negative and
sparse indices are permitted.

The optional `class:` property on a `header:` or value-list `content:` entry
references one of these class definitions. It is valid only with an integer
[data type](#supported-data-types). The raw integer remains the stored value;
the class supplies its display label.

```yml
sds:
  name: ModelOut
  classes:
    - class: keyword
      values:
        -1: UNKNOWN
        0: a
        1: b
        26: zero
  content:
    - value: predicted_class
      type: int32_t
      class: keyword
    - value: confidence
      type: float
```

### Data block header

The optional `header:` list describes a fixed-size user data header at the beginning of every value-list data block. This header is part of the data block and is distinct from the standard 8-byte SDS record header that contains the timeslot and block size.

The `header:` node can be applied only when `content:` contains `value:` entries. It cannot be combined with `audio:` or `image:` content.

Each value in `header:` occurs exactly once per data block and uses the same value properties as a [`content:` value](#value-list-data-stream):

`header:`                            |          | Description
:------------------------------------|:--------:|:-------------------------------
`- value:`                           | Required | Name of the header value
&nbsp;&nbsp;&nbsp; `type:`           | Required | [Data type](#supported-data-types) of the header value
&nbsp;&nbsp;&nbsp; `class:`          | Optional | Global [class name](#classes) for an integer value
&nbsp;&nbsp;&nbsp; `dim-x:`          | Optional | Array size x; default: 1
&nbsp;&nbsp;&nbsp; `dim-y:`          | Optional | Array size y; default: 1
&nbsp;&nbsp;&nbsp; `offset:`         | Optional | Offset of the header value; default: 0
&nbsp;&nbsp;&nbsp; `scale:`          | Optional | Scale factor of the header value; default: 1.0
&nbsp;&nbsp;&nbsp; `unit:`           | Optional | Physical unit of the header value

The binary layout of a data block is:

```txt
[fixed-size header values][content data]
```

The block size stored in the SDS record includes both parts. When `header:` is omitted, the data block starts directly with the content data, preserving compatibility with existing SDS metadata and data files.

### Data blocks, records, and values

An SDS stream contains data blocks. One data block represents one application operation, typically one DSP processing step or ML inference. A data block contains zero or more records, and each record contains the values listed under `content:` in the specified order. For temporal data, these records are also called samples.

For a `value:` list, the data block repeats the described content record layout after the optional header. The number of content records is calculated as:

```txt
content record count = (block size - header size) / content record size
```

When `header:` is omitted, its size is zero. The remaining content size must be an exact multiple of the content record size. A data block with a header and zero content records has a block size equal to the header size.

The meaning of multiple records depends on the stream:

- **Temporal sequence:** Records were acquired consecutively. `sample-frequency:` specifies their rate and therefore the time interval between them. For example, one motion-inference block may contain 125 consecutive accelerometer samples.
- **Result collection:** Records were produced by the same operation and share the block timeslot. `sample-frequency:` is omitted because the records are not a temporal sequence. For example, one object-detection block may contain a variable number of detected objects.

The timeslot identifies the complete data block or application operation. It does not provide an individual acquisition time for every record. When exact per-record times are required, include a timestamp as another value in each record.

### Value-list data stream

Typically describes the sample layout of a sensor data stream or the output of ML algorithms. A data block may contain several samples as shown in the picture above. The `sample-frequency:` should be specified when the data stream uses a discrete sample rate.

With `dim-x:` and `dim-y:` arrays can be composed. The equivalent representation in C is "*type name[dim-y][dim-x]*".

`content:`                           |          | Description
:------------------------------------|:--------:|:-------------------------------
`- value:`                           | Required | Name of the value
&nbsp;&nbsp;&nbsp; `type:`           | Required | [Data type](#supported-data-types) of the value
&nbsp;&nbsp;&nbsp; `class:`          | Optional | Global [class name](#classes) for an integer value
&nbsp;&nbsp;&nbsp; `dim-x:`          | Optional | Array size x; default: 1
&nbsp;&nbsp;&nbsp; `dim-y:`          | Optional | Array size y; default: 1
&nbsp;&nbsp;&nbsp; `offset:`         | Optional | Offset of the value; default: 0
&nbsp;&nbsp;&nbsp; `scale:`          | Optional | Scale factor of the value; default: 1.0
&nbsp;&nbsp;&nbsp; `unit:`           | Optional | Physical unit of the value

The following examples show metadata files for several value-list data streams.

#### Example: Gyroscope data

The following `sensorX.sds.yml` describes the binary layout of the `sensorX` data stream:

```yml
sds:                   # describes a synchronous data stream
  name: sensorX        # user defined name
  description: Gyroscope stream with 1KHz sample rate, plus additional user data
  sample-frequency: 1000
  content:
    - value: x         # Value name is 'x'
      type:  uint16_t  # stored using a 16-bit unsigned int
      scale: 0.2       # value is scaled by 0.2
      unit: dps        # base unit of the value
    - value: y
      type: uint16_t
      scale: 0.2
      unit: dps
    - value: z
      type: uint16_t
      unit: dps        # scale 1.0 is default
    - value: temp
      type: float
      unit: degree Celsius
    - value: raw
      type: uint16_t   # raw data, no scale or unit given
    - value: flag
      type: uint32_t   # application-defined flag bits
```

#### Example: Time-of-Flight data

The following `ToF.sds.yml` metadata describes data from a Time-of-Flight sensor:

```yml
sds:                   # describes a synchronous data stream
  name: ToF            # user defined name
  description: Time-of-Flight sensor with 8x8 matrix
  content:
    - value: distance  # Value name is 'distance'
      type:  uint16_t  # stored using a 16-bit unsigned int
      dim-x: 8
      dim-y: 8
```

#### Example: Motion-inference input

The following `Motion.sds.yml` metadata describes motion samples used together as the input to one inference:

```yml
sds:
  name: motion
  description: Motion samples used for one inference
  sample-frequency: 1000
  content:
    - value: x
      type: float
    - value: y
      type: float
    - value: z
      type: float
```

One record contains the three values `x`, `y`, and `z` and has a size of 12 bytes. A data block containing 125 records has a block size of 1500 bytes. The records form a temporal sequence sampled at 1 kHz, while the complete block is processed by one inference and has one timeslot.

#### Example: Object-detection output

The following `Object.sds.yml` metadata describes a variable-size collection of objects produced by one inference. The header stores the number of detected objects once, followed by one content record for each object:

```yml
sds:
  name: detections
  description: 0 - n objects detected in one inference
  classes:
    - class: object
      values:
        0: person
        1: bicycle
        2: car
  header:
    - value: count
      type: uint32_t
  content:
    - value: class_id
      type: uint32_t
      class: object
    - value: confidence
      type: float
    - value: x
      type: uint32_t
    - value: y
      type: uint32_t
    - value: width
      type: uint32_t
    - value: height
      type: uint32_t
```

The header has a size of 4 bytes and one detection record has a size of 24 bytes. For example, a block size of 244 bytes contains the 4-byte header and 10 object detections. The number of detections may vary between blocks and is calculated as `(block size - 4) / 24`. The header `count` value is expected to match this calculated record count. `sample-frequency:` is omitted because all detections are results of the same inference and share the block timeslot.

!!! Note
    - A variable-size segmentation mask cannot be described as a fixed-size detection record. It may be stored in a separate image or mask stream and correlated with the detection stream using the same timeslot.

### Audio data stream

Describes audio data format, typically used for a microphone data stream.

`content:`                             |          | Description
:--------------------------------------|:--------:|:-------------------------------
`- audio:`                             | Required | Audio format specification
&nbsp;&nbsp;&nbsp; `bit-depth:`        | Required | Bits per audio sample
&nbsp;&nbsp;&nbsp; `channels:`         | Required | Number of interleaved audio channels
&nbsp;&nbsp;&nbsp; `format:`           | Optional | Audio format used; default: `pcm`; currently only `pcm` is supported

**Example:**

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

### Image data stream

Describes the image data format, typically used for a camera data stream.

`content:`                           |          | Description
:------------------------------------|:--------:|:-------------------------------
`- image:`                           | Required | Image (camera data) format specification
&nbsp;&nbsp;&nbsp; `pixel_format:`   | Required | Pixel format identifier
&nbsp;&nbsp;&nbsp; `width:`          | Required | Number of pixels per row (integer >= 1)
&nbsp;&nbsp;&nbsp; `height:`         | Required | Number of rows (integer >= 1)
&nbsp;&nbsp;&nbsp; `stride_bytes:`   | Optional | Bytes per row for single-plane formats (see note)
&nbsp;&nbsp;&nbsp; `planes:`         | Optional | Per-plane stride for multi-plane formats (2..3 entries, see note)

`planes:`                             |          | Per-plane metadata list
:-------------------------------------|:--------:|:-------------------------------
`- stride_bytes:`                     | Required | Bytes per row for this plane (integer >= 1)

!!! Note
    - For `image:`, exactly one of `stride_bytes:` or `planes:` must be provided.

Template files for various image data formats are located in [`schema/image_format`](https://github.com/ARM-software/SDS-Framework/tree/main/schema/image_format).
These templates are listed below and use Linux V4L2 references.

`pixel_format:` | Template file | V4L2 reference page
:---------------------|:--------------|:------------------
`RAW8` | `RAW8.sds.yml` | [Luma-Only formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-luma.html) *(GREY family)*
`RAW10` | `RAW10.sds.yml` | [10-bit Bayer (expanded to 16-bit)](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-srggb10.html)
`RGB565` | `RGB565.sds.yml` | [RGB formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-rgb.html)
`RGB888` | `RGB888.sds.yml` | [RGB formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-rgb.html) *(RGB24)*
`NV12` | `NV12.sds.yml` | [Planar YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-planar.html)
`NV21` | `NV21.sds.yml` | [Planar YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-planar.html)
`I420` | `I420.sds.yml` | [Planar YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-planar.html) *(YUV420 / YU12 family)*
`NV16` | `NV16.sds.yml` | [Planar YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-planar.html)
`NV61` | `NV61.sds.yml` | [Planar YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-planar.html)
`YUYV` | `YUYV.sds.yml` | [Packed YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-packed-yuv.html)
`UYVY` | `UYVY.sds.yml` | [Packed YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-packed-yuv.html)
`YUV422P` | `YUV422P.sds.yml` | [Planar YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-planar.html)
`YUV444` | `YUV444.sds.yml` | [Packed YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-packed-yuv.html) *(packed 4:4:4)*
`YUV444P` | `YUV444P.sds.yml` | [Planar YUV formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-yuv-planar.html) *(YUV444M family)*

!!! Note
    - When RAW10 is packed (4 pixels in 5 bytes), use [10-bit packed Bayer formats](https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/pixfmt-srggb10p.html).

**Example:**

```yml
sds:
  name: Video Stream - RGB888
  description: RGB888 video frames from camera
  sample-frequency: 24
  content:
    - image:
        pixel_format: RGB888
        width: 1280
        height: 720
        stride_bytes: 3840   # 3 bytes per pixel
```

## SDS Data Tag Files

An SDS data tag file assigns labels to data blocks in one or more SDS data streams. Tags can describe ground truth, classifications, activities, data quality, or other annotations. Applications include keyword spotting, activity recognition, and image classification.

Data tag files use YAML and the following filename format:

```txt
[<stream-name>.]<label>.sds-tag.yml
```

The optional `<stream-name>` determines the scope of the tags:

- `<stream-name>.<label>.sds-tag.yml` contains tags derived from and applied to the specified stream.
- `<label>.sds-tag.yml` contains sensor-fusion tags applied to multiple streams with the same `<label>`.

The filename determines the stream and recording scope; these values are not repeated in the YAML content. A data tag file applies to matching recorded `<stream-name>.<label>.sds` files and playback-generated `<stream-name>.<label>.p.sds` files. Streams sharing a sensor-fusion tag file must use the same timeslot domain and `tick-frequency`.

### Data Tag Format

The `sds-tag:` root node contains an optional description and a required list
of tags. The list may initially be empty, for example when a viewer creates a
new data tag file:

`sds-tag:`                              |          | Description
:---------------------------------------|:--------:|:-------------------------------
&nbsp;&nbsp;&nbsp; `description:`       | Optional | Additional descriptive text
&nbsp;&nbsp;&nbsp; `tags:`              | Required | List of zero or more data tag entries

An empty data tag file has the following content:

```yml
sds-tag:
  tags: []
```

Each entry in the `tags:` list describes one tag:

`tags:`                                 |          | Description
:---------------------------------------|:--------:|:-------------------------------
`- value:`                              | Required | One tag value or a non-empty list of tag values
&nbsp;&nbsp;&nbsp; `class:`             | Optional | Global [class name](#classes) associated with the tag value
&nbsp;&nbsp;&nbsp; `timeslot:`          | Required | Timeslot at which the tag value is reached
&nbsp;&nbsp;&nbsp; `end-timeslot:`      | Optional | First timeslot at which the tag value no longer applies

The required `timeslot:` value specifies when the tag value is reached and is the start of the tag. The optional `end-timeslot:` value specifies the end of an interval:

- Without `end-timeslot:`, the tag marks the data block at `timeslot:`.
- With `end-timeslot:`, the tag applies to the interval `timeslot <= t < end-timeslot`.

Tags do not continue implicitly. A tag that covers more than one timeslot must specify `end-timeslot:`, which must be greater than `timeslot:`.

The optional `class:` node associates the tag with a globally named class. Each
tag value must match a label in that class. When `class:` is omitted, the tag
value is free-form and is not connected to a class definition. A class used by
a data tag must be defined in the SDS metadata of at least one applicable
stream. If several applicable streams define it, their mappings must be
identical.

The `value:` node accepts a string, number, boolean, or a non-empty list of these scalar values. A list assigns multiple values in one tag entry to the same timeslot or interval. List order is insignificant and duplicate values are not allowed. Multiple tag entries may overlap, including entries with the same `class`.

### Data Tag Examples

The following `Camera.0.sds-tag.yml` assigns object annotations derived from
and applied to the `Camera.0.sds` and `Camera.0.p.sds` streams. It uses the
`object` class defined in the object-detection metadata example above:

```yml
sds-tag:
  description: Object-detection ground truth
  tags:
    - value: person
      class: object
      timeslot: 1234
    - value: [bicycle, car]
      class: object
      timeslot: 2000
      end-timeslot: 3000
```

The following `0.sds-tag.yml` assigns activity and quality labels across all streams with label `0`:

```yml
sds-tag:
  description: Sensor-fusion activity labels
  tags:
    - value: [walking, waving]
      class: activity
      timeslot: 4000
      end-timeslot: 5000
    - value: uncertain
      class: quality
      timeslot: 4200
      end-timeslot: 4300
```

Viewer visibility settings are stored in the project `*.sdsio.yml` file and are
described by the [`streams:`](utilities.md#streams) node. Interactive viewer
changes do not modify `*.sds.yml` metadata files because those files describe
only the binary data structure.

## Code Example

The following code snippets show how to use **SDS** for recording sensor data. In this case an accelerometer data stream is recorded.

```c
#include "sds.h"

// variable definitions
struct {                        // sensor data stream format
  uint16_t x;
  uint16_t y;
  uint16_t z;
} accelerometer [30];           // number of samples in one data stream record

sdsId_t *accel_id;              // data stream id
uint8_t  accel_buf[(sizeof(accelerometer)*2)+2048];     // data stream buffer for circular buffer handling
uint32_t timeslot;
int32_t  n;                     // number of bytes written to data stream
     :
// *** function calls ***
   sdsInit(NULL);               // init SDS
     :
   // open data stream for writing (recording)
   accel_id = sdsOpen("Accel", sdsModeWrite, accel_buf, sizeof(accel_buf));
     :
   // write data in accelerometer buffer with a timeslot from the RTOS kernel.
   timeslot = osKernelGetTickCount();
   n = sdsWrite(accel_id, timeslot, accelerometer, sizeof(accelerometer));
   if (n != sizeof(accelerometer)) {
     ... // unexpected size returned, error handling
   }
     :
  sdsClose(accel_id);           // close data stream
```

## Buffer Size

The size of the data stream buffer depends on several factors such as:

- the communication interface technology that may impose specific buffer size requirements to maximize data transfer rates.
- the frequency of the algorithm execution. Fast execution speeds may require a larger buffer.

As a guideline, the buffer size should be at least **(2 × block size) + 2 KB**.  
The minimum recommended buffer size is **4 KB**.

## SDSIO-Server Protocols

The SDSIO-Server communicates with the firmware using the [SDSIO-Server Firmware Protocol](#sdsio-server-firmware-protocol) over supported physical interfaces,
including Ethernet, Wi-Fi, USB, debugger, and serial (USART) connections.
It communicates with the monitor program through the [Monitor Interface](#sdsio-server-monitor-interface) over a network connection,
typically via the loopback (localhost) interface.

![SDSIO-Server Protocols](images/SDSIO-Server-Protocols.png)

## SDSIO-Server Firmware Protocol

The [SDSIO-Server](utilities.md#sdsio-server) uses a simple protocol for data exchange between a host computer and the embedded target that integrates an [SDSIO Interface](sdsio.md). The protocol assumes that communication to the SDSIO-Server is ensured by the underlying transport technology (TCP/IP or USB); therefore, no additional checks are implemented.

The following conventions describe the **command semantics** used in the following documentation:

Symbol     | Description
:----------|:----------------------
\>         | Prefix indicating the direction: Command from target firmware to SDSIO-Server on the host computer.
<          | Prefix indicating the direction: Response from SDSIO-Server to target firmware.
WORD       | 32-bit value (low byte first).
****       | The field above has exactly one occurrence.
++++       | The field above has a variable length.

**Commands:**

Commands are sent from the embedded target to the host computer running the SDSIO-Server.

ID  | Name            | Description
:--:|:----------------|:------------------------
1   | SDSIO_CMD_OPEN  | Open an SDS data file
2   | SDSIO_CMD_CLOSE | Close an SDS data file
3   | SDSIO_CMD_WRITE | Write to an SDS data file
4   | SDSIO_CMD_READ  | Read from an SDS data file
5   | SDSIO_CMD_PING  | Ping SDSIO-Server
6   | SDSIO_CMD_FLAGS | SDS control flags update request from host
7   | SDSIO_CMD_INFO  | Send control information to host

Each **Command** starts with a **Header (4 Words = 16 bytes)** followed by **optional data** of variable length.
Depending on the Command, the SDSIO-Server replies with a **Response** that includes a **Header** with the same ID
as the Command and may contain **additional data**.

!!! Note
    - The SDSIO_CMD_FLAGS Response is not a reply to the SDSIO_CMD_FLAGS Command; rather, it is an asynchronous Response sent by the host.

**SDSIO_CMD_OPEN**

The Command with ID = **1** (SDSIO_CMD_OPEN) opens an SDS data file on the host computer.
`Mode` defines `read` (value = 0) or `write` (value = 1) operation. `Len of Stream Name` is the size of the string in bytes.

SDS data filenames use the following file format: `<name>.<label>.sds`, where `<name>` is the stream name used as the base filename
of the SDS data file and `<label>` is a user label or index depending on usage (for details see section [Filenames](#filenames)).

```txt
| WORD |  WORD  | WORD | WORD **************|+++++++++++++|
>  1   |   0    | Mode | Len of Stream Name | Stream Name |
|******|********|******|********************|+++++++++++++|
```

The Response with ID = **1** (SDSIO_CMD_OPEN) provides a `Handle` that is used to identify the file in subsequent Commands.

```txt
| WORD |  WORD  | WORD | WORD *******|
<  1   | Handle | Mode | 0           |
|******|********|******|*************|
```

**SDSIO_CMD_CLOSE**

The Command with ID = **2** (SDSIO_CMD_CLOSE) closes an SDS data file on the host computer.
The `Handle` is the identifier obtained with **SDSIO_CMD_OPEN**.
There is no Response from the SDSIO-Server to this Command.

```txt
| WORD |  WORD  | WORD | WORD |
>  2   | Handle |  0   |  0   |
|******|********|******|******|
```

**SDSIO_CMD_WRITE**

The Command with ID = **3** (SDSIO_CMD_WRITE) writes data to an SDS data file on the host computer.
The `Handle` is the identifier obtained with **SDSIO_CMD_OPEN**.
`Size` specifies the size of `Data` in bytes.
There is no Response from the SDSIO-Server to this Command.

```txt
| WORD |  WORD  | WORD | WORD |++++++|
>  3   | Handle |  0   | Size | Data |
|******|********|******|******|++++++|
```

**SDSIO_CMD_READ**

The Command with ID = **4** (SDSIO_CMD_READ) reads data from an SDS data file on the host computer.
The `Handle` is the identifier obtained with **SDSIO_CMD_OPEN**.
`Size` specifies the number of bytes to read.

```txt
| WORD |  WORD  | WORD | WORD |
>  4   | Handle | Size |  0   |
|******|********|******|******|
```

The Response with ID = **4** (SDSIO_CMD_READ) provides the data read from an SDS data file on the host computer.
`Size` specifies the size of `Data` in bytes that was read and `Status` with nonzero = end of stream, else 0.

```txt
| WORD |  WORD  |  WORD  | WORD |++++++|
<  4   | Handle | Status | Size | Data |
|******|********|********|******|++++++|
```

**SDSIO_CMD_PING**

The Command with ID = **5** (SDSIO_CMD_PING) verifies if the SDSIO-Server is active and reachable on the host.

```txt
| WORD | WORD | WORD | WORD |
>  5   |  0   |  0   |  0   |
|******|******|******|******|
```

The Response with ID = **5** (SDSIO_CMD_PING) returns the `Status` with nonzero = server active, else 0.

```txt
| WORD | WORD |  WORD  | WORD |
<  5   |  0   | Status |  0   |
|******|******|********|******|
```

**SDSIO_CMD_FLAGS**

The asynchronous Response with ID = **6** (SDSIO_CMD_FLAGS) contains the SDS control flags update information from the host.
This Response can arrive at any time when the host wants to update the SDS control flags.
It can also precede a Response to any other command (e.g., SDSIO_CMD_OPEN or SDSIO_CMD_READ), but it cannot be sent by the host
while a Response to another Command is in progress.
The `Set Mask` specifies the bits to set in the `sdsFlags` and the `Clear Mask` specifies the bits to clear in the `sdsFlags`.

```txt
| WORD | WORD     | WORD       | WORD |
<  6   | Set Mask | Clear Mask |  0   |
|******|**********|************|******|
```

**SDSIO_CMD_INFO**

The Command with ID = **7** (SDSIO_CMD_INFO) sends control information (sdsFlags, sdsIdleRate and error information) to the host. There is no Response from the SDSIO-Server to this Command.

- `sdsFlags` is the current value of that global variable.
- `sdsIdleRate` is the current value of that global variable, value 0xFFFFFFFF indicates that idle rate information is not valid.
- `Error Len` specifies the size of the `Error Data`, value 0 indicates that no error occurred.

```txt
| WORD | WORD     | WORD        | WORD      |++++++++++++|
>  7   | sdsFlags | sdsIdleRate | Error Len | Error Data |
|******|**********|*************|***********|++++++++++++|
```

`Error Data` contains the information from `sdsError` global structure and has the following format.

```txt
| WORD   | WORD |+++++++++++++++++++|
| Status | Line | Filename (string) |
|********|******|+++++++++++++++++++|
```

## SDSIO-Server Monitor Interface

The [SDSIO-Server](utilities.md#sdsio-server) provides an additional TCP socket that may be used by a monitor program to observe
SDS file activity and control `sdsFlags` in the firmware.
The monitor interface is enabled with command line option `--mon-port <port>`.

The following conventions describe the **command and message semantics** used in the following documentation:

Symbol     | Description
:----------|:----------------------
\>         | Prefix indicating the direction: Command sent from the Monitor program to the SDSIO-Server.
<          | Prefix indicating the direction: Response or asynchronous message sent from the SDSIO-Server to the Monitor program.
WORD       | 32-bit value (low byte first).
****       | The field above has exactly one occurrence.
++++       | The field above has a variable length.

**Commands and Messages:**

Commands are sent to the SDSIO-Server which replies with a response (depending on command).
SDSIO-Server can also send asynchronous messages at any time when not processing a command.

ID  | Name               | Description
:--:|:-------------------|:------------------------
1   | SDSIO_MON_OPEN     | Information about the SDS file open operation (message)
2   | SDSIO_MON_CLOSE    | Information about the SDS file close operation (message)
6   | SDSIO_MON_FLAGS    | Monitor program request to the SDSIO-Server to update SDS control flags in the firmware and optionally select a play step
7   | SDSIO_MON_INFO     | Information update received from the firmware and forwarded to the Monitor program (message)
8   | SDSIO_MON_SHUTDOWN | Monitor program request to the SDSIO-Server to complete current tasks and shut down gracefully

Each **Command or Message** starts with a **Header (4 Words = 16 bytes)** followed by **optional data** of variable length.
Depending on the Command, the SDSIO-Server replies with a **Response** that includes a **Header** with the same ID
as the Command and may contain **additional data**.

**SDSIO_MON_OPEN**

The Message with ID = **1** (SDSIO_MON_OPEN) is sent whenever an SDS data file is opened by the SDSIO-Server.
`Mode` defines `read` (value = 0) or `write` (value = 1) operation. `Filename Len` is the size of the string in bytes and `Filename` is the name of the file (including path).

```txt
| WORD | WORD | WORD | WORD | WORD ********|++++++++++|
<  1   |  0   | Mode |  0   | Filename Len | Filename |
|******|******|******|******|**************|++++++++++|
```

**SDSIO_MON_CLOSE**

The Message with ID = **2** (SDSIO_MON_CLOSE) is sent whenever an SDS data file is closed by the SDSIO-Server.
`Filename Len` is the size of the string in bytes and `Filename` is the name of the file (including path).

```txt
| WORD | WORD | WORD | WORD | WORD ********|++++++++++|
<  2   |  0   |  0   |  0   | Filename Len | Filename |
|******|******|******|******|**************|++++++++++|
```

**SDSIO_MON_FLAGS**

The Command with ID = **6** (SDSIO_MON_FLAGS) is used by the Monitor program to request an update of the SDS control flags in the firmware.
The `Set Mask` specifies the bits to set in the `sdsFlags` and the `Clear Mask` specifies the bits to clear in the `sdsFlags`.
The `Play Step` value selects a `play:` step from the `*.sdsio.yml` file before the flag update is applied.
This command does not generate a response from the SDSIO-Server.

```txt
| WORD | WORD     | WORD       | WORD      |
>  6   | Set Mask | Clear Mask | Play Step |
|******|**********|************|***********|
```

The `Play Step` field accepts a zero-based step number or the special all-steps value:

- `0` to `N - 1`: select one of the `N` configured `play:` steps (`0` selects the first step).
- `0xFFFFFFFF`: select all configured `play:` steps.

Selecting a `Play Step` does not start playback by itself. To select and start a play step, set the `SDS_FLAG_START` and `SDS_FLAG_PLAYBACK` bits in `Set Mask` together with the desired `Play Step` value.
When `Play Step` is `0xFFFFFFFF`, the SDSIO-Server automatically starts each subsequent step after the previous step completes.

**SDSIO_MON_INFO**

The Message with ID = **7** (SDSIO_MON_INFO) contains status information received by the SDSIO-Server from the firmware,
including sdsFlags, sdsIdleRate, and error information.
The message is sent to the Monitor program whenever the SDSIO-Server receives updated information from the firmware,
as well as upon the initial connection to the Monitor program.

- `sdsFlags` is the current value of that global variable in the firmware.
- `sdsIdleRate` is the current value of that global variable in the firmware, value 0xFFFFFFFF indicates that idle rate information is not valid.
- `Error Len` specifies the size of the `Error Data`, value 0 indicates that no error occurred in the firmware.

```txt
| WORD | WORD     | WORD        | WORD      |++++++++++++|
<  7   | sdsFlags | sdsIdleRate | Error Len | Error Data |
|******|**********|*************|***********|++++++++++++|
```

`Error Data` contains the information from `sdsError` global structure and has the following format.

```txt
| WORD   | WORD |+++++++++++++++++++|
| Status | Line | Filename (string) |
|********|******|+++++++++++++++++++|
```

**SDSIO_MON_SHUTDOWN**

The Command with ID = **8** (SDSIO_MON_SHUTDOWN) is used by the Monitor program to request the SDSIO-Server to complete any ongoing operations,
signal to the firmware that it will stop operating, and shut down gracefully.

```txt
| WORD | WORD | WORD | WORD |
>  8   |  0   |  0   |  0   |
|******|******|******|******|
```

!!! Note
    When shutdown is initiated, all data streams will be closed by the SDSIO-Server. Ideally it should be initiated when the user application has completed playback or recording and closed all data streams.

## SDSIO Message Sequence

This section describes the states and the message sequence of the SDS framework when using the [SDSIO-Server](utilities.md#sdsio-server).
It contains the following threads that execute on the target.

- **sdsControlThread**: Control thread that organizes the overall execution.
- **AlgorithmThread**: Executes the algorithm under test.
- **sdsThread**: SDS worker thread.
- **SDSIO-Server**: SDSIO-Server running on the host computer.

!!! Note
    - The command `SDSIO_CMD_FLAGS` is sent asynchronously by the SDSIO-Server.

The `sdsControlThread` handles a state machine with the following states:

States                   | Description
:------------------------|:------------
SDS_STATE_INACTIVE       | Streaming is not active; waiting for flag info from SDSIO-Server
SDS_STATE_CONNECTED      | Device (client) is connected to SDSIO-Server (host), but streaming is not active
SDS_STATE_START          | Request to start streaming, open streams and get ready for read/write operations
SDS_STATE_ACTIVE         | Streaming is active
SDS_STATE_STOP_REQ       | Request to stop streaming and close open streams
SDS_STATE_STOP_DONE      | Streaming has stopped
SDS_STATE_END            | Request to end streaming (e.g., no more playback data is available)
SDS_STATE_RESET          | Request to reset the device

The following flowcharts show the state transition in context with the messages that are exchanged with the `SDSIO-Server`.

**Connect flowchart**

```mermaid
sequenceDiagram
    participant sdsControlThread
    activate sdsControlThread

    participant Server as SDSIO-Server<br/>(host)

    Note over sdsControlThread: sdsInit
    Note right of sdsControlThread: SDS_STATE_INACTIVE 
    loop every 100 ms
      Note over sdsControlThread: sdsExchange
      activate Server
      Server-->>sdsControlThread: SDSIO_CMD_FLAGS: set SDS_FLAG_ALIVE
      sdsControlThread-->>Server: SDSIO_CMD_INFO
    end
    Note right of sdsControlThread: SDS_STATE_CONNECTED 
    deactivate sdsControlThread
    deactivate Server
```

!!! Note
    - When the command `SDSIO_CMD_FLAGS` sets SDS_FLAG_ALIVE, the `sdsControlThread` transitions to SDS_STATE_CONNECTED.
    - When `SDSIO_CMD_INFO` is sent more than 10 times without a `SDSIO_CMD_FLAGS` response, the `sdsControlThread` transitions into the SDS_STATE_INACTIVE.

**Recording start flowchart**

```mermaid
sequenceDiagram
    participant sdsControlThread
    activate sdsControlThread
    participant AlgorithmThread
    activate AlgorithmThread
    participant SDSIO as sdsThread
    activate SDSIO
    participant Server as SDSIO-Server<br/>(host)
    activate Server

    Note right of sdsControlThread: SDS_STATE_CONNECTED 

    loop every 100 ms
      Note over sdsControlThread: sdsExchange
      Server->>sdsControlThread: SDSIO_CMD_FLAGS
      sdsControlThread->>Server: SDSIO_CMD_INFO
    end

    Server-->>sdsControlThread: SDSIO_CMD_FLAGS: set SDS_FLAG_START
    Note right of sdsControlThread: SDS_STATE_START

    Note over sdsControlThread: sdsOpen<br/>(all streams)
    sdsControlThread->>Server: SDSIO_CMD_OPEN
    Server->>sdsControlThread: Response

    Note right of sdsControlThread: SDS_STATE_ACTIVE

    loop periodic
        Note over AlgorithmThread: sdsWrite
        AlgorithmThread->>SDSIO: Buffered data reached or crossed threshold
        loop send all data from buffer
            SDSIO->>Server: SDSIO_CMD_WRITE
        end
    end

    deactivate sdsControlThread
    deactivate AlgorithmThread
    deactivate SDSIO
    deactivate Server
```

**Recording stop flowchart**

```mermaid
sequenceDiagram
    participant sdsControlThread
    activate sdsControlThread

    participant AlgorithmThread
    activate AlgorithmThread
    participant SDSIO as sdsThread
    activate SDSIO
    participant Server as SDSIO-Server<br/>(host)
    activate Server

    Note right of sdsControlThread: SDS_STATE_ACTIVE 

    loop every 100 ms
      Note over sdsControlThread: sdsExchange
      Server->>sdsControlThread: SDSIO_CMD_FLAGS
      sdsControlThread->>Server: SDSIO_CMD_INFO
    end

    Server-->>sdsControlThread: SDSIO_CMD_FLAGS: clear SDS_FLAG_START
    Note right of sdsControlThread: SDS_STATE_STOP_REQ
    loop send all data from buffer
        SDSIO->>Server: SDSIO_CMD_WRITE
    end
    Note right of sdsControlThread: SDS_STATE_STOP_DONE

    Note over sdsControlThread: sdsClose<br/>(all streams)
    sdsControlThread->>Server: SDSIO_CMD_CLOSE
    Note right of sdsControlThread: SDS_STATE_CONNECTED

    deactivate AlgorithmThread
    deactivate SDSIO
    deactivate Server
    deactivate sdsControlThread
```

**Playback flowchart**

```mermaid
sequenceDiagram
    participant sdsControlThread
    activate sdsControlThread
    participant AlgorithmThread
    activate AlgorithmThread
    participant SDSIO as sdsThread
    activate SDSIO
    participant Server as SDSIO-Server<br/>(host)
    activate Server

    Note right of sdsControlThread: SDS_STATE_CONNECTED 

    loop every 100 ms
      Note over sdsControlThread: sdsExchange
      Server->>sdsControlThread: SDSIO_CMD_FLAGS
      sdsControlThread->>Server: SDSIO_CMD_INFO
    end

    Server-->>sdsControlThread: SDSIO_CMD_FLAGS: set SDS_FLAG_START and SDS_FLAG_PLAYBACK
    Note right of sdsControlThread: SDS_STATE_START

    Note over sdsControlThread: sdsOpen<br/>(all streams)
    sdsControlThread->>Server: SDSIO_CMD_OPEN
    Server->>sdsControlThread: Response

    loop read data until threshold is reached
        sdsControlThread->>Server: SDSIO_CMD_READ
        Server->>sdsControlThread: Data
    end
  
    Note right of sdsControlThread: SDS_STATE_ACTIVE

    loop periodic
        Note over AlgorithmThread: sdsRead
        AlgorithmThread->>SDSIO: Buffer data falls below threshold
        loop read data to fill the buffer
            SDSIO->>Server: SDSIO_CMD_READ
            Server-->>SDSIO: Data
        end
    end

    Server-->>SDSIO: No more data

    Server->>AlgorithmThread: End of Stream (EOS)
    Note over AlgorithmThread: sdsRead = SDS_EOS

    AlgorithmThread->>sdsControlThread: End of Stream (EOS)
    Note right of sdsControlThread: SDS_STATE_STOP_REQ
    Note right of sdsControlThread: SDS_STATE_STOP_DONE

    Note over sdsControlThread: sdsClose<br/>(all streams)
    sdsControlThread->>Server: SDSIO_CMD_CLOSE
    Note right of sdsControlThread: SDS_STATE_CONNECTED

    deactivate sdsControlThread
    deactivate AlgorithmThread
    deactivate SDSIO
    deactivate Server
```
