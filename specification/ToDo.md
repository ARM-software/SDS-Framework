# ToDo

## DONE: Data Tags

Extend `documentation/theory.md` with a file type for data tags (labelling).

- Name format: `[<stream-name>.]<label>.sds-tag.yml`.
- When `<stream-name>` is present, the tags are derived from and apply to that
  specific stream.
- When `<stream-name>` is omitted, the file describes sensor-fusion tags that
  apply to multiple streams with the same `<label>`.
- A data tag file applies to matching recorded `*.sds` files and
  playback-generated `*.p.sds` files.
- A tag entry associates a tag with either one timeslot or a time interval.
- Multiple tags may cover the same timeslot or interval. Multiple values of the
  same tag class are also valid.
- Example tags include keyword classes (`1`, `2`, `3`) and camera-image classes
  (`rock`, `paper`, `scissors`).
- Use `sds-tag:` as the root node. The required `tags:` node is a list that may
  initially be empty. Each entry under `tags:` contains:
  - `class:`: optional reference to a globally named class, for example
    `gesture`, `activity`, or `quality`. When omitted, the entry represents an
    unclassified, free-form label.
  - `value:`: either one scalar value or a non-empty list of values of the same
    type. Supported scalar values are strings, numbers, and booleans. A list has
    set semantics: order is insignificant and duplicate values are not allowed.
  - Required `timeslot:` specifies when the tag value is reached and is the
    start of the tag. Optional `end-timeslot:` specifies the first timeslot at
    which the tag no longer applies.
- Intervals are half-open: `timeslot <= t < end-timeslot`.
- Without `end-timeslot:`, the tag applies only to the data block at
  `timeslot:`; tags do not continue implicitly.
- The filename determines the stream and recording scope, so these values are
  not repeated in the YAML content.
- Sensor-fusion streams must use the same timeslot domain and `tick-frequency`.
- Define the YAML structure and add schema support based on this example:

  ```yml
  sds-tag:
    description: Gesture and activity labels
    tags:
      - value: rock
        class: gesture
        timeslot: 1234

      - value: [walking, waving]
        class: activity
        timeslot: 2000
        end-timeslot: 3000
  ```

## DONE: Introduce Header

As described in https://github.com/orgs/ARM-software/projects/15?pane=issue&itemId=100266636&issue=ARM-software%7CSDS-Framework%7C59

The header must support structured algorithm output rather than only the current
flat value list. For example, a person- or object-detection result can contain a
variable number of detected objects, with a set of values for each object. The
[CMSIS-Executorch Traffic Counter](https://github.com/Arm-Examples/CMSIS-Executorch-Traffic-Counter)
is an example use case.

The structure describes only the recorded data. The SDS viewer must be able to
display this structured, variable-length output, for example as a table in the
area that currently shows the raw value list.

The optional `header:` node applies only to value-list data streams and cannot
be combined with `audio:` or `image:` content.

## DONE: Class labels for indexed values

Many ML outputs store a numeric class index rather than a free-form numeric
value. The SDS metadata should be able to associate such an index with its
human-readable class label.

For example, `speech-app/test/ModelOut.sds.yml` contains the integer values
`predicted_class` and `expected_class`. Both use the same class mapping defined
by `kWordLabels` in `speech-app/src/app_main.cpp`; the special index `-1`
represents `UNKNOWN`.

The agreed behavior is:

- Define reusable class maps in `*.sds.yml`. Class names are global within an
  SDS project so that streams and data tags can refer to the same class. Every
  definition with the same class name must contain the same mapping.
- Do not support external class-label files initially.
- Allow only an integer `header:` or `content:` value to reference a named class
  map.
- Allow `sds-tag.tags[].class` to reference the same named class map. When it is
  present, each tag `value` is a label from that class; when it is omitted, the
  tag value is free-form.
- Map explicit numeric indices to labels so that sparse and negative values are
  supported. Indices must be unique within a class; duplicate labels are
  permitted.
- Keep the stored numeric value unchanged. A viewer can display both the raw
  index and its label, for example `26 (zero)`.
- When an index is not present in the class map, display the raw value with `?`
  in place of a label rather than treating the data block as invalid.
- Continue to plot the stored numeric index in graphical views.

A possible starting format is:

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
    - value: expected_class
      type: int32_t
      class: keyword
```

The connection from a data tag to the same class is explicit:

```yml
sds-tag:
  tags:
    - class: keyword
      value: zero
      timeslot: 1234
```

## SDS View

Revise the SDS view by first creating a feature specification
(`sds-view-specification.md`).

- Describe the overall screen layout first to establish consistent terminology,
  then describe the functionality.
- The specification describes viewer features and behavior only. Required YAML
  and schema changes are tracked in this `ToDo.md`, not specified in the viewer
  document.

The overall view should show:

- The applicable `*.sds-tag.yml` file.
- SDS data files for one `<label>`, using the streams selected in
  `sdsio.streams`.

The data format of each stream comes from its `*.sds.yml` file. Initially there
are three stream viewers: image (video), audio, and value list. For a value list,
the user can select the values to display graphically. Structured variable-length
algorithm output must also be viewable, for example in a table.

### Stream error indication

Stream statistics need an indicator when a problem affects a stream. Before
specifying the indicator and its interaction, classify the possible conditions
and decide which are errors, warnings, or normal states.

Candidate stream-local errors that can prevent reliable decoding include:

- Missing or unreadable `*.sds.yml` metadata or SDS data files.
- Metadata that does not conform to `sds.schema.json`.
- A truncated SDS record header or payload, or a block size that extends beyond
  the data file.
- A value-list block size that is smaller than its fixed header or whose
  remaining content is not a multiple of the content-record size.
- An audio or image block size that is incompatible with its metadata.

Candidate cross-stream or annotation warnings include:

- Different `tick-frequency` values or timeslot domains among displayed streams
  that are expected to be synchronized.
- Displayed streams whose time ranges do not overlap.
- No matching timeslots among displayed streams within an overlapping time
  range.
- A data tag outside the time range of every applicable stream.
- A class reference that cannot be resolved, conflicting definitions of the
  same global class, or a classified tag value that is not in its class.
- A structured-output header count that does not match the number of decoded
  content records.
- A `hide-values:` entry that no longer names a value in the stream metadata.

The following are expected states and should not be reported as errors by
themselves:

- A stream has no block at the current time-cursor position.
- A valid zero-size data block is present.
- A data tag file is absent or contains `tags: []`.
- A stored class index is not mapped; the viewer displays `?` for its label.

Some conditions concern one stream, while synchronization conditions concern a
set of streams. Decide whether a cross-stream condition appears in every
affected stream's statistics or in a view-level status area. Also define whether
"no matching timeslots" means no exact match at all or uses an allowed time
tolerance; asynchronous streams must not be reported as erroneous merely because
they do not have a block at every common cursor position.

## DONE: Schema files

The various `*.yml` formats will be extended for data tags, structured algorithm
output, stream selection, viewer configuration, and persistence of SDS views.
All YAML-format decisions made during this work must be implemented in the
corresponding JSON Schema files under `schema/` as part of today's work. This
includes updating `schema/sds.schema.json` and `schema/sdsio.schema.json`, and
adding a schema for `*.sds-tag.yml` if data tags remain a separate file type.
Add or update representative YAML examples and schema-validation tests where
applicable.

### DONE: Viewer configuration and persistence

- Keep `*.sds.yml` files as pure descriptions of the binary data structure.
  Interactive viewer changes must not modify these files.
- Use `*.sdsio.yml` as the user-defined project/view file. It stores portable
  viewer configuration that should be shared with the project:

  Persistent value                         | Scope      | Description
  :----------------------------------------|:-----------|:-------------------------------
  Hidden stream                            | Per stream | `display: hide` records that the stream panel is not selected in the **Displayed Streams** control.
  Hidden graphical values                  | Per stream | `hide-values:` lists value names whose graphical checkboxes are disabled in a value-list stream.

  Streams and graphical values are shown by default. Store only the exceptions:

  ```yml
  sdsio:
    streams:
      - name: Camera
        display: hide

      - name: ModelOut
        hide-values: [name1, name2]
  ```

  An omitted `display:` node means that the stream is shown. Initially, `hide`
  is the only explicit `display:` value. An omitted or empty `hide-values:` list
  means that all values are selected for graphical display. The stream viewer
  type is derived from the corresponding `*.sds.yml` metadata and is not stored
  in `*.sdsio.yml`.

  The order of `sdsio.streams` determines the stream-panel order. The metadata
  order determines the value order; neither requires another persistence value.
- Do not persist transient editor state initially. The recording label, visible
  time range, time-cursor timeslot, stream heading/content column width, and
  vertical scroll position return to their defaults when a view is opened.
  Workspace-local persistence can be added later if needed.

- Do not persist values that can be derived from other state:
  - The selected data block is derived from the time cursor.
  - Data Tag lane visibility is derived from the presence of an applicable
    `*.sds-tag.yml` file.
  - Stream statistics and decoded content are derived from the data and
    metadata files.
  - Plot colors are assigned deterministically to selected values. The color
    indicator uses the same assignment, so no color value is stored unless
    user-configurable colors are introduced later.
- Define schema support after the viewer feature specification establishes the
  required configuration concepts.
