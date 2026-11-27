# SDS View Specification

<!-- markdownlint-disable MD013 -->
<!-- markdownlint-disable MD060 -->

## Scope

SDS View displays and correlates data from multiple SDS streams belonging to one recording label. It also displays the data tags that apply to the selected recording. All displayed data shares one time axis so that stream content and tags can be inspected at the same timeslot.

This document specifies the viewer layout, terminology, and user-visible behavior. It does not specify the YAML formats used to configure or persist a view.

## Terminology

Term                    | Meaning
:-----------------------|:--------------------------------------------------------------
**Recording set**       | SDS data files with one `<label>` that are opened together.
**Workspace**           | Synchronized editor area containing the time ruler, optional tag lane, and stream panels.
**Time cursor**         | Shared position used to inspect all streams and tags at one timeslot.
**Data tag lane**       | Conditional time-based display of all applicable point or interval data tags.
**Stream panel**        | Container representing one selected SDS stream.
**Stream heading**      | Stream name taken from `sdsio.streams[].name`.
**Stream statistics**   | Stream description, total data-block count, and selected data-block size in bytes.
**Stream content**      | Type-specific information and controls for the selected data block.
**Stream viewer area**  | Type-specific graphical representation of stream data.

## Input files

One view operates on a recording set identified by one `<label>` and consists of:

- One or more selected `<stream-name>.<label>.sds` or `<stream-name>.<label>.p.sds` data files.
- One `<stream-name>.sds.yml` metadata file for each selected stream.
- Any applicable `<stream-name>.<label>.sds-tag.yml` or `<label>.sds-tag.yml` data tag files.

The selected streams are members of the same project and are configured by `sdsio.streams` in the project `*.sdsio.yml` file.

## Viewer configuration

The project `*.sdsio.yml` file stores the persistent viewer selections. The
canonical YAML format is defined by the
[`sdsio.streams`](../documentation/utilities.md#streams) node.

Viewer selection          | Stored in `sdsio.streams[]`
:--------------------------|:-------------------------------
Hidden stream             | The stream entry contains `display: hide`.
Hidden graphical value    | The value name is included in the stream entry's `hide-values:` list.

Streams and graphical values are selected by default. Selecting a stream removes
its `display: hide` node; clearing a stream adds it. Selecting a graphical value
removes its name from `hide-values:`; clearing a value adds its name.

Viewer interactions update only the project `*.sdsio.yml` file. They do not
modify `*.sds.yml` metadata files. Other editor state, including the visible
time range, time cursor, column width, and scroll position, is not persisted.

## Overall screen layout

SDS View is an editor containing a toolbar, a shared time ruler, and stream panels. When an applicable `*.sds-tag.yml` file is present, one data tag lane is shown below the time ruler. The time ruler, optional tag lane, and stream viewer areas use the same horizontal time scale and are a synchronized viewing space. A shared time cursor extends through the tag lane, when present, and all stream viewers.

The workspace scrolls vertically when the selected stream panels do not fit. Horizontal navigation changes the visible time range for all time-based lanes and stream viewer areas together.

The left column containing the stream heading and stream content can be resized but cannot be collapsed completely. Its minimum width is 80 px. The stream viewer areas use the remaining horizontal space and are the primary viewing area.

```txt
+---------------------------------------------------------------------------------------+
| Toolbar                                                                               |
+------------------------+--------------------------------------------------------------+
|                        | Time ruler                                                   |
|                        | Data Tag lane (only when tag file is present)                |
+------------------------+--------------------------------------------------------------+
| Stream heading         | Stream statistics                                            |
| Stream content         | Stream viewer area                                           |
+------------------------+--------------------------------------------------------------+
| Stream heading         | Stream statistics                                            |
| Stream content         | Stream viewer area                                           |
+------------------------+--------------------------------------------------------------+
| Statusbar                                                                             |
+---------------------------------------------------------------------------------------+
```

### Toolbar

The toolbar contains commands that affect the complete view, including navigation, timeline zoom, and stream selection. Toolbar buttons use icons from the [Visual Studio Code Codicon library](https://microsoft.github.io/vscode-codicons/dist/codicon.html) and provide a text tooltip with the control name and description.

The following controls are required:

Control             | Control type           | VS Code Codicon | Feature
:-------------------|:-----------------------|:-----------------|:-------------------------------
**Displayed Streams** | Multi-select drop-down | `list-selection` | Lists the entries from `sdsio.streams` and controls which stream panels are displayed. Checked entries are visible; unchecked entries are hidden. The selection is stored as described in [Viewer configuration](#viewer-configuration).
**Zoom In**         | Button                 | `zoom-in`        | Reduces the visible time range while preserving its center position. This changes the SDS timeline scale, not the VS Code window zoom.
**Zoom Out**        | Button                 | `zoom-out`       | Increases the visible time range while preserving its center position. This changes the SDS timeline scale, not the VS Code window zoom.
**Zoom to Fit**     | Button                 | `screen-full`     | Adjusts the visible time range to show the complete time span of all displayed streams and applicable data tags.
**Previous Block**  | Button                 | `arrow-left`      | Moves the shared time cursor to the previous timeslot containing a data block in any displayed stream.
**Next Block**      | Button                 | `arrow-right`     | Moves the shared time cursor to the next timeslot containing a data block in any displayed stream.
**Add Data Tag File** | Button                 | `new-file`       | Opens a selection for a stream-specific or sensor-fusion tag file and creates the applicable `*.sds-tag.yml` file for the selected recording label. The new file contains an empty `tags:` list.

Changing the displayed-stream selection updates the stream panels without changing the selected recording label or the current time range.

### Time ruler

The time ruler shows the visible time range and provides the common horizontal reference for tags and stream data. Timeslot values are converted to time using the stream `tick-frequency`.

### Data Tag lane

A single data tag lane appears directly below the time ruler only when an applicable `*.sds-tag.yml` file is present. It displays all applicable data tags along the common time axis. Point tags mark one timeslot and interval tags span their start and stop timeslots. When no applicable data tag file is present, the data tag lane is omitted and consumes no screen space.

After an empty data tag file is created, the data tag lane is visible but does
not contain any tag markers.

Sensor-fusion and stream-specific tags share this lane. Their visual presentation identifies tag type and scope without adding another tag lane.

### Stream panel

A stream panel is the visual container for one selected SDS stream. Stream panels are arranged vertically and remain aligned to the common time axis.

Each stream panel contains:

- A **stream heading** that identifies the stream.
- **Stream statistics** that show the stream description, total data-block count, and selected data-block size.
- **Stream content** that presents type-specific information and controls for the selected data block.
- A **stream viewer area** that presents the type-specific graphical view.

The stream name appears only once, in the stream heading.

### Stream heading

The stream heading shows the `name:` of the corresponding entry in `sdsio.streams`. It contains no second copy of the stream name from the SDS metadata or data filename.

### Stream statistics

Stream statistics contain the stream description, total number of data blocks in the stream, and selected data-block size, using this format:

```txt
<description> blocks: <number> size: <bytes> bytes
```

`<description>` is the optional `sds.description` value from the stream metadata. It is omitted when the metadata does not provide a description.

`blocks:` reports the total number of data blocks in the stream. `size:` reports the size of the currently selected data block.

### Stream content

Stream content occupies the left side of a stream panel below the stream heading. Its information and controls depend on whether the stream is an [image stream](#image-stream), [audio stream](#audio-stream), or [value-list stream](#value-list-stream).

### Stream viewer area

The stream viewer area occupies the right side of a stream panel. It presents an image, audio waveform, or selected value plots as specified by the stream type. Time-based views use the shared horizontal time scale and remain aligned with the time ruler, the data tag lane when present, and other stream panels.

### Status bar

The status bar reports the recording label, visible time range, cursor timeslot, and loading or validation status.

## Image stream

An image stream is identified by an `image:` entry in `sds.content`.

### Stream content

The stream content area shows the image format and dimensions from the stream metadata:

- `pixel_format`
- `width` × `height`

The content area does not provide graphical-value checkboxes for an image stream.

### Stream viewer area

The stream viewer area displays the decoded image from the data block selected by the shared time cursor. Moving to another data block updates the displayed image. The image is scaled to fit the available viewer area while preserving its aspect ratio.

## Audio stream

An audio stream is identified by an `audio:` entry in `sds.content`.

### Stream content

The stream content area shows the audio format from the stream metadata:

- `format`
- `bit-depth`
- `channels`
- `sample-frequency`

The content area does not provide graphical-value checkboxes for an audio stream.

### Stream viewer area

The stream viewer area displays the audio samples as a waveform on the shared time axis. The data block selected by the shared time cursor is visually distinguishable from the other audio data.

## Value-list stream

A value-list stream is identified by one or more `value:` entries in `sds.content`. It can also contain the optional `sds.header` values defined for each data block.

### Stream content

The stream content area shows the value names from the metadata and the decoded values from the data block selected by the shared time cursor.

Each graphically selectable scalar value has a row containing:

- A checkbox that controls whether the value is shown in the stream viewer area.
- A color indicator that is shown only when the checkbox is selected. Its color
  matches the color used to represent that value in the stream viewer area.
- The value name from the corresponding `sds.header[].value` or `sds.content[].value` entry.
- The decoded value from the selected data block.

When a value references a class definition, the decoded value is shown as the
stored numeric index followed by its class label, for example `2 (car)`. The
same representation is used in value tooltips. An unmapped index is shown with
`?` in place of a label, for example `7 (?)`, and does not make the data block
invalid. The checkbox selects the complete value, not individual class labels.

When a data block contains a header, its values are shown once. When it contains multiple content records, the repeated values are shown for every record in a table.

Changing a checkbox affects only the graphical representation. Unselected values remain visible in the stream content area. Value selections apply to the complete stream, are stored in the project `*.sdsio.yml` file as described in [Viewer configuration](#viewer-configuration), and are not changed when another data block is selected.

### Stream viewer area

The stream viewer area plots only the values selected by the stream-content
checkboxes. Each selected value is graphically distinguishable and uses the
color shown by its indicator in the stream content area. Values are plotted on
the shared time axis.

Header values are plotted once per data block. Content values are plotted according to their record and sampling semantics. Variable-length records remain available in the stream-content table even when they cannot be represented as a time-based plot.

For a value that references a class, the graph plots its stored numeric index.
The class label is descriptive and does not replace the numeric plot value.
