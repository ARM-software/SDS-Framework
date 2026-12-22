# Copyright (c) 2023-2026 Arm Limited. All rights reserved.
#
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the License); you may
# not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an AS IS BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Python SDS Data Converter

try:
    import argparse
    import csv
    import json
    import sys
    import wave
    from struct import calcsize, unpack

    import cv2
    import numpy as np
    import pandas as pd
    import yaml
except ImportError as err:
    print(f"SDS-Convert: Failed to import module: {err}")
except Exception as e:
    print(f"SDS-Convert: Exception: {type(e).__name__}")

SDS_CONVERT_VERSION = "3.2.2"

class RecordManager:
    def __init__(self):
        self.HEADER_SIZE    = 8
        self.TIMESLOT_SIZE  = 4
        self.data_buff      = bytearray()
        self.timeslot       = []
        self.data_size      = []

    # Flush data buffer
    def __flush(self):
        self.data_buff      = bytearray()
        self.timeslot       = []
        self.data_size      = []

    # Private function for retrieving data from record
    def __getRecord(self, file):
        record = bytearray(file.read(self.HEADER_SIZE))
        if len(record) == self.HEADER_SIZE:
            self.timeslot.append(unpack("I", record[:self.TIMESLOT_SIZE])[0])
            self.data_size.append(unpack("I", record[self.TIMESLOT_SIZE:])[0])
            self.data_buff.extend(bytearray(file.read(self.data_size[-1])))

    # Extract all data from .sds recording and return a dictionary
    # Dictionary consists of: timeslot, data_size, raw_data
    def getData(self, file):
        record_num = 0

        while True:
            self.__getRecord(file)
            if len(self.timeslot) == record_num:
                break
            else:
                record_num += 1

        data = {"timeslot"  : self.timeslot, \
                "data_size" : self.data_size, \
                "raw_data"  : self.data_buff}

        self.__flush()

        return data


def getSampleFrequency(meta_data):
    if "sample-frequency" in meta_data:
        return meta_data["sample-frequency"]
    if "frequency" in meta_data:
        # Support legacy name
        return meta_data["frequency"]
    return None

def requireSampleFrequency(sample_frequency, convert_format):
    if sample_frequency is None:
        sys.exit(f"Error: {convert_format} conversion requires `sample-frequency` in the metadata file")
    if not sample_frequency > 0:
        sys.exit(f"Error: Sample frequency must be greater than 0 (f = {sample_frequency})")
    return sample_frequency

def getAudioMetadata(meta_data, sample_frequency):
    if len(meta_data) != 1 or "audio" not in meta_data[0]:
        sys.exit("Error: Audio WAV conversion requires an `audio:` node in the metadata content")

    audio_meta = meta_data[0]["audio"]
    for field in ("bit-depth", "channels"):
        if field not in audio_meta:
            sys.exit(f"Error: Audio metadata is missing `{field}:`")

    if "format" in audio_meta and audio_meta["format"] != "pcm":
        sys.exit(f"Error: Unsupported audio format: {audio_meta['format']}")

    sample_frequency = requireSampleFrequency(sample_frequency, "Audio WAV")
    if not audio_meta["bit-depth"] > 0:
        sys.exit(f"Error: Audio bit depth must be greater than 0 (bits = {audio_meta['bit-depth']})")
    if audio_meta["bit-depth"] % 8 != 0:
        sys.exit(f"Error: Audio bit depth must be a whole number of bytes (bits = {audio_meta['bit-depth']})")
    if not audio_meta["channels"] > 0:
        sys.exit(f"Error: Audio channels must be greater than 0 (channels = {audio_meta['channels']})")

    return audio_meta, sample_frequency

def requireValueMetadata(meta_data, convert_format):
    for entry in meta_data:
        if "value" not in entry or "type" not in entry:
            content_type = next((key for key in ("image", "audio") if key in entry), "non-value")
            sys.exit(f"Error: {convert_format} conversion requires `value:` content entries; found `{content_type}:`")

def requireValueMetadataMap(meta_data, convert_format):
    for stream_name in meta_data:
        requireValueMetadata(meta_data[stream_name]["content"], convert_format)

# Convert C style data type to Python style
def getDataType(data_type):
    if   data_type == "int8_t":
        d_type = "b"
    elif data_type == "uint8_t":
        d_type = "B"
    elif data_type == "int16_t":
        d_type = "h"
    elif data_type == "uint16_t":
        d_type = "H"
    elif data_type == "int32_t":
        d_type = "i"
    elif data_type == "uint32_t":
        d_type = "I"
    elif data_type == "float":
        d_type = "f"
    elif data_type == "double":
        d_type = "d"
    else:
        print(f"Unknown data type: {data_type}, defaulting to uint32_t\n")
        d_type = "I"

    return d_type

# Select correct Qeexo sensor data name
def qeexoColumnName(sensor_name):
    if   sensor_name == 'Accelerometer':
        qeexo_name = 'accel'
    elif sensor_name == 'Gyroscope':
        qeexo_name = 'gyro'
    elif sensor_name == 'Magnometer':
        qeexo_name = 'magno'
    elif sensor_name == 'Temperature':
        qeexo_name = 'temperature'
    elif sensor_name == 'Humidity':
        qeexo_name = 'humidity'
    elif sensor_name == 'Pressure':
        qeexo_name = 'pressure'
    elif sensor_name == 'Microphone':
        qeexo_name = 'microphone'
    elif sensor_name == 'Analog microphone':
        qeexo_name = 'microphone_analog'
    elif sensor_name == 'Light':
        qeexo_name = 'light'
    elif sensor_name == 'Ambient light':
        qeexo_name = 'ambient'
    elif sensor_name == 'RCDA':
        qeexo_name = 'rcda'
    elif sensor_name == 'ETOH':
        qeexo_name = 'etoh'
    elif sensor_name == 'TVOC':
        qeexo_name = 'tvoc'
    elif sensor_name == 'IAQ':
        qeexo_name = 'iaq'
    elif sensor_name == 'ECO2':
        qeexo_name = 'eco2'
    elif sensor_name == 'RMOX':
        qeexo_name = 'rmox'
    elif sensor_name == 'Low power accelerometer':
        qeexo_name = 'accel_lowpower'
    elif sensor_name == 'High sensitivity accelerometer':
        qeexo_name = 'accel_highsensitive'
    else:
        qeexo_name = sensor_name.lower()

    return qeexo_name


# Open CSV file and read it's contents
def readCSV(filename):
    # Potential AutoML CSV V2 columns that are not sensors, and so should be ignored.
    EXCLUDE_QX_CSVV2_COLS = ('timeslot', 'index', 'event', 'label', 'data_type', 'seconds', 'recording_id', 'event_id')
    global sensors, csv_data

    try:
        csv_data = pd.read_csv(f'{filename}.csv')

        sensors = csv_data.columns.tolist()
        sensors = set(sensors) - set(EXCLUDE_QX_CSVV2_COLS)
    except Exception as e:
        sys.exit(f"Error in readCSV(): {e}")

# Open CSV file and create writer
def createCSV(filename):
    global csv_file, writer

    try:
        csv_file = open(f"{filename}.csv", "w", encoding="utf-8", newline="")
        writer = csv.writer(csv_file)
    except Exception as e:
        sys.exit(f"Error in createCSV(): {e}")

# Open JSONL file for writing
def createJSONL(filename):
    global jsonl_file

    try:
        jsonl_file = open(f"{filename}.jsonl", "w", encoding="utf-8", newline="")
    except Exception as e:
        sys.exit(f"Error in createJSONL(): {e}")

# Open WAV file for writing
def createWAV(filename):
    global wave_file

    try:
        wave_file = wave.open(f"{filename}.wav", "wb")
    except Exception as e:
        sys.exit(f"Error in createWAV(): {e}")

# Decodes one binary SDS data block into lists of values, using the metadata to interpret its layout
def decodeDataBlock(meta_data, raw_data, apply_scale_offset):
    # If the metadata file specifies a header, the data block must begin with that header
    header_metadata = [header_item for header_item in meta_data.get("header", []) for _ in range(header_item.get("dim-x", 1) * header_item.get("dim-y", 1))]
    header_data = [[] for _ in header_metadata]
    header_types = [getDataType(channel["type"]) * channel.get("dim-x", 1) * channel.get("dim-y", 1) for channel in meta_data.get("header",  [])]
    header_format = "=" + "".join(header_types)
    header_size = calcsize(header_format)

    # Data block may contain zero or more content groups; content_count is the number of content groups in the data block
    content_metadata = [content_item for content_item in meta_data.get("content", []) for _ in range(content_item.get("dim-x", 1) * content_item.get("dim-y", 1))]
    content_data = [[] for _ in content_metadata]
    content_types = [getDataType(channel["type"]) * channel.get("dim-x", 1) * channel.get("dim-y", 1) for channel in meta_data.get("content", [])]
    content_format = "=" + "".join(content_types)
    content_size = calcsize(content_format)
    content_count = (len(raw_data) - header_size + content_size - 1) // content_size if content_size > 0 else 0

    if content_size == 0:
        raise ValueError(f"Metadata content must not be empty")

    if len(raw_data) < header_size:
        print(f"Invalid data block size ({len(raw_data)} bytes). Header requires {header_size} bytes.")
        return header_data, content_data

    if (len(raw_data) - header_size) % content_size != 0:
        print(f"Invalid data block size ({len(raw_data)} bytes). Expected a {header_size}-byte header followed by zero or more {content_size}-byte groups.")

    # Decode header data according to metadata file
    if header_size != 0:
        header = unpack(header_format, raw_data[:header_size])

        for header_item_idx, value in enumerate(header):
            header_data[header_item_idx].append(value)

    # If data block contains only header or 0 data besides 
    if (len(raw_data) - header_size) == 0:
        return header_data, content_data

    # Decode content data according to metadata file, and apply scale and offset to values if specified
    for content_idx in range(content_count):
        content_offset = header_size + (content_idx * content_size)
        group = raw_data[content_offset:content_offset + content_size]
        if len(group) == content_size:
            content = unpack(content_format, group)
        else:
            content = []
            field_offset = 0
            for channel in content_metadata:
                field_format = "=" + getDataType(channel["type"])
                field_size = calcsize(field_format)
                content.append(unpack(field_format, group[field_offset:field_offset + field_size])[0]
                               if field_offset + field_size <= len(group) else None)
                field_offset += field_size

        for content_item_idx, value in enumerate(content):
            if apply_scale_offset == True and value is not None:
                content_item = content_metadata[content_item_idx]
                value_scale = content_item.get("scale", 1)
                value_offset = content_item.get("offset", 0)
                value = (value * value_scale) + value_offset

            content_data[content_item_idx].append(value)

    return header_data, content_data

# Decode SDS data and write it to CSV file.
def write_SDS_to_CSV(args, data, meta_data, sample_frequency, tick_frequency):
    normalize = args.normalize
    csv_start_timeslot = args.start_timeslot
    csv_stop_timeslot = args.stop_timeslot

    # Generate columns for each value in each record of a block
    csv_header = ['timeslot']

    # process metadata header
    for value in meta_data.get("header", []):
        value_name = value["value"]
        if "dim-x" not in value:
            csv_header.append(value_name)
        elif "dim-y" not in value:
            csv_header.extend(f"{value_name}_x{x}" for x in range(value["dim-x"]))
        else:
            csv_header.extend(f"{value_name}_x{x}_y{y}" for y in range(value["dim-y"]) for x in range(value["dim-x"]))

    # process metadata content
    # max_content_cnt is maximum number of times that content described by metadata can fit into largest data block
    max_content_cnt = 1
    header_size  = calcsize("=" + "".join(getDataType(channel["type"]) * channel.get("dim-x", 1) * channel.get("dim-y", 1) for channel in meta_data.get("header",  [])))
    content_size = calcsize("=" + "".join(getDataType(channel["type"]) * channel.get("dim-x", 1) * channel.get("dim-y", 1) for channel in meta_data.get("content", [])))
    if sample_frequency is None and data["data_size"]:
        max_data_size = max(data["data_size"])
        if max_data_size < header_size:
            raise ValueError(f"Maximum data block size ({max_data_size}) is smaller than the header size ({header_size})")
        max_content_cnt = (max_data_size - header_size + content_size - 1) // content_size
    for i in range(max_content_cnt):
        for value in meta_data.get("content", []):
            value_name = f'{value["value"]}_{i}' if max_content_cnt > 1 else value["value"]
            if "dim-x" not in value:
                csv_header.append(value_name)
            elif "dim-y" not in value:
                csv_header.extend(f"{value_name}_x{x}" for x in range(value["dim-x"]))
            else:
                csv_header.extend(f"{value_name}_x{x}_y{y}" for y in range(value["dim-y"]) for x in range(value["dim-x"]))

    # Write header to CSV file
    writer.writerow(csv_header)

    # Convert ticks to seconds
    timeslot = [t / tick_frequency for t in data["timeslot"]]
    data_size = data["data_size"]

    cnt = 0
    cnt_max = len(timeslot)

    while True:
        # Break while loop if end of file is reached
        if cnt == cnt_max:
            break

        # Extract one data block and remove it from buffer so next loop cycle uses next data block
        raw_data  = data["raw_data"][:data_size[cnt]]
        data["raw_data"] = data["raw_data"][data_size[cnt]:]

        # Convert raw data according to description in meta data
        record_row = decodeDataBlock(meta_data, raw_data, apply_scale_offset=True)

        # For temporal samples (if sampling-frequency is given)
        #   - for zero-size data blocks generate expected number of empty samples
        #   - if header exists do not generate empty samples
        # For non-temporal samples (if sampling-frequency is not given)
        #   - extend data records containing less than maximum number of objects to maximum number of objects
        if sample_frequency is not None and header_size == 0:
            if data_size[cnt] == 0:
                if cnt < cnt_max - 1:
                    duration = timeslot[cnt + 1] - timeslot[cnt]
                else:
                    duration = timeslot[cnt] - timeslot[cnt - 1] if cnt else 0
                n_samples = max(1, round(duration * sample_frequency))
                record_row = ([], [[""] * n_samples for _ in record_row[1]])
        else:
            if data_size[cnt] < header_size + (max_content_cnt * content_size):
                empty_objects = max_content_cnt - ((data_size[cnt] - header_size) // content_size)

        csv_timeslot = timeslot[cnt]
        # Normalize output timeslots
        if normalize:
            csv_timeslot -= timeslot[0]
        # Without a sample frequency, records share the block timeslot
        if sample_frequency is None:
            # If start/stop timeslot parameters are specified, write header to output file
            # when timeslots are between selected boundaries
            if (csv_start_timeslot is None) or (csv_timeslot >= csv_start_timeslot):
                if (csv_stop_timeslot is None) or (csv_timeslot < csv_stop_timeslot):
                    csv_row = ([value for values in record_row[0] for value in values] if header_size else []) + [values[i] if i < len(values) else "" for i in range(max_content_cnt) for values in record_row[1]]
                    writer.writerow([float(csv_timeslot)] + (csv_row or [""] * (len(csv_header) - 1)))
                else:
                    break
            cnt += 1
            continue
        # Get number of samples in this record
        n_samples = len(record_row[1][0]) if record_row[1] else 0
        # Interpolate timeslots if there is more than one data point in this record
        if sample_frequency is not None and n_samples > 1:
            # Reuse previous time difference to interpolate timeslots for final record
            if cnt == (cnt_max-1):
                if cnt == 0:
                    csv_timeslot_next = csv_timeslot
                else:
                    csv_timeslot_next = csv_timeslot + (csv_timeslot - csv_timeslot_previous)
            else:
                csv_timeslot_next = timeslot[cnt + 1]
                if normalize:
                    csv_timeslot_next -= timeslot[0]
            # Interpolate timeslots between current and next record, based on the number of
            # data points in current record
            sample_times = np.linspace(csv_timeslot, csv_timeslot_next,  n_samples + 1)[:-1]
        else:
            sample_times = [csv_timeslot]
        csv_timeslot_previous = csv_timeslot
        # Write generated CSV row to output file
        for sample_idx, sample_time in enumerate(sample_times):
            # If start/stop timeslot parameters are specified, write to output file
            # when timeslots are between selected boundaries
            if (csv_start_timeslot is None) or (sample_time >= csv_start_timeslot):
                if (csv_stop_timeslot is None) or (csv_stop_timeslot > sample_time):
                    csv_row = [value for values in record_row[0] for value in values] + [values[sample_idx] if sample_idx < len(values) else "" for values in record_row[1]]
                    writer.writerow([float(sample_time)] + csv_row)
                else:
                    break
        cnt += 1

    csv_file.close()


# Decode SDS data and write it to JSONL file.
def write_SDS_to_JSONL(args, data, meta_data, sample_frequency, tick_frequency):
    normalize = args.normalize
    jsonl_start_timeslot = args.start_timeslot
    jsonl_stop_timeslot = args.stop_timeslot

    # Create a json field by using metadata and values
    def create_jsonl_field(metadata, decoded, sample_idx):
        jsonl_field = {}
        object_idx = 0
        for value in metadata:
            dim_x = value.get("dim-x", 1)
            dim_y = value.get("dim-y", 1)
            objects = decoded[object_idx:object_idx + dim_x * dim_y]
            object_idx += dim_x * dim_y
            values = [object[sample_idx] if sample_idx < len(object) else "" for object in objects]
            values.extend([""] * (dim_x * dim_y - len(values)))
            if "dim-y" in value:
                jsonl_field[value["value"]] = [values[y * dim_x:(y + 1) * dim_x] for y in range(dim_y)]
            elif "dim-x" in value:
                jsonl_field[value["value"]] = values
            else:
                jsonl_field[value["value"]] = values[0]
        return jsonl_field

    # Calculate header size
    header_size = calcsize("=" + "".join(getDataType(channel["type"]) * channel.get("dim-x", 1) * channel.get("dim-y", 1) for channel in meta_data.get("header", [])))

    # Convert ticks to seconds
    timeslot = [t / tick_frequency for t in data["timeslot"]]
    data_size = data["data_size"]

    cnt = 0
    cnt_max = len(timeslot)

    while True:
        # Break while loop if end of file is reached
        if cnt == cnt_max:
            break

        # Extract one data block and remove it from buffer so next loop cycle uses next data block
        raw_data  = data["raw_data"][:data_size[cnt]]
        data["raw_data"] = data["raw_data"][data_size[cnt]:]

        # Convert raw data according to description in meta data
        record_row = decodeDataBlock(meta_data, raw_data, apply_scale_offset=True)

        # For temporal samples (if sampling-frequency is given)
        #   - for zero-size data blocks generate expected number of empty samples
        #   - if header exists do not generate empty samples
        if sample_frequency is not None and header_size == 0:
            if data_size[cnt] == 0:
                if cnt < cnt_max - 1:
                    duration = timeslot[cnt + 1] - timeslot[cnt]
                else:
                    duration = timeslot[cnt] - timeslot[cnt - 1] if cnt else 0
                n_samples = max(1, round(duration * sample_frequency))
                record_row = ([], [[""] * n_samples for _ in record_row[1]])

        jsonl_timeslot = timeslot[cnt]
        # Normalize output timeslots
        if normalize:
            jsonl_timeslot -= timeslot[0]
        # Without a sample frequency, records share the block timeslot
        if sample_frequency is None:
            # If start/stop timeslot parameters are specified, write header to output file
            # when timeslots are between selected boundaries
            if (jsonl_start_timeslot is None) or (jsonl_timeslot >= jsonl_start_timeslot):
                if (jsonl_stop_timeslot is None) or (jsonl_timeslot < jsonl_stop_timeslot):
                    jsonl_row = {"timeslot": float(jsonl_timeslot)}
                    header = create_jsonl_field(meta_data.get("header", []), record_row[0], 0)
                    if meta_data.get("header"):
                        jsonl_row["header"] = [header] if header else []
                    jsonl_row["content"] = []
                    n_samples = len(record_row[1][0]) if record_row[1] else 0
                    for i in range(n_samples):
                        values = create_jsonl_field(meta_data.get("content", []), record_row[1], i)
                        if values:
                            jsonl_row["content"].append(values)
                    jsonl_file.write(json.dumps(jsonl_row) + "\n")
                else:
                    break
            cnt += 1
            continue
        # Get number of samples in this record
        n_samples = len(record_row[1][0]) if record_row[1] else 0
        # Interpolate timeslots if there is more than one data point in this record
        if sample_frequency is not None and n_samples > 1:
            # Reuse previous time difference to interpolate timeslots for final record
            if cnt == (cnt_max-1):
                if cnt == 0:
                    jsonl_timeslot_next = jsonl_timeslot
                else:
                    jsonl_timeslot_next = jsonl_timeslot + (jsonl_timeslot - jsonl_timeslot_previous)
            else:
                jsonl_timeslot_next = timeslot[cnt + 1]
                if normalize:
                    jsonl_timeslot_next -= timeslot[0]
            # Interpolate timeslots between current and next record, based on the number of
            # data points in current record
            sample_times = np.linspace(jsonl_timeslot, jsonl_timeslot_next,  n_samples + 1)[:-1]
        else:
            sample_times = [jsonl_timeslot]
        jsonl_timeslot_previous = jsonl_timeslot
        # Write generated JSONL row to output file
        for sample_idx, sample_time in enumerate(sample_times):
            # If start/stop timeslot parameters are specified, write to output file
            # when timeslots are between selected boundaries
            if (jsonl_start_timeslot is None) or (sample_time >= jsonl_start_timeslot):
                if (jsonl_stop_timeslot is None) or (jsonl_stop_timeslot > sample_time):
                    jsonl_row = {"timeslot": float(sample_time)}
                    content = create_jsonl_field(meta_data.get("content", []), record_row[1], sample_idx)
                    jsonl_row["content"] = [content] if content else []
                    jsonl_file.write(json.dumps(jsonl_row) + "\n")
                else:
                    break
        cnt += 1

    jsonl_file.close()


# Write data to CSV file using Qeexo V2 format
def write_SDS_QeexoV2CSV(args, data, meta_data):
    interval = args.interval
    normalize = args.normalize
    csv_start_timeslot = args.start_timeslot
    csv_stop_timeslot = args.stop_timeslot

    csv_header = ['timeslot']
    for sensor in meta_data:
        sensor_name = qeexoColumnName(sensor)
        csv_header.append(sensor_name)
    csv_header.append('label')

    writer.writerow(csv_header)

    # Set sensor position counters to 0 and extract base timeslots for each sensor
    cnt = {}
    cnt_old = {}
    timeslot_base = []
    for sensor in data:
        cnt_old[sensor] = 0
        cnt[sensor] = 0
        timeslot_base.append(data[sensor]["timeslot"][0])

    # Select timeslot with lowest value and round to first next interval
    csv_timeslot_base = (min(timeslot_base) // interval) * interval
    csv_timeslot = csv_timeslot_base + interval

    while True:
        # Create a list of lists, based on the number of sensors
        csv_row = [[] for i in range(0, len(data.keys()))]
        sensor_idx = 0

        for sensor in data:
            timeslot = data[sensor]["timeslot"]
            data_size = data[sensor]["data_size"]

            # Check if end of file is reached. If it is, skip current sensor
            # Otherwise store current position counter in cnt_old
            if cnt[sensor] < len(timeslot):
                cnt_old[sensor] = cnt[sensor]
            else:
                continue

            # Increment position counter of this sensor if elapsed time in record
            # is less than next CSV timeslot
            while timeslot[cnt[sensor]] < csv_timeslot:
                cnt[sensor] += 1
                # Break while loop if end of file is reached
                if cnt[sensor] == len(timeslot):
                    break

            # Calculate number of data bytes for current timeslot
            n_bytes = sum(data_size[cnt_old[sensor]:cnt[sensor]])

            # Extract needed data and flush used bytes from buffer
            raw_data = data[sensor]["raw_data"][:n_bytes]
            data[sensor]["raw_data"] = data[sensor]["raw_data"][n_bytes:]

            # Convert raw data according to description in meta data
            _, content_data = decodeDataBlock(meta_data[sensor], raw_data, apply_scale_offset=False)

            # Group every n-th element of each channel into a list
            csv_data = []
            if len(content_data) > 1:
                for i in range(0, len(content_data[0])):
                    tmp_data = []
                    for channel in range(0, len(content_data)):
                        tmp_data.append(content_data[channel][i])
                    csv_data.append(tmp_data)
            elif len(content_data) == 1:
                csv_data = content_data[0]

            # Insert sensor data for this CSV timeslot
            csv_row[sensor_idx] = csv_data
            sensor_idx += 1

        # Write current row into CSV file and increment CSV timeslot by one interval.
        # If there is no data present in this row, exit while loop without writing to the file.
        if csv_row != [[] for i in range(0, len(data.keys()))]:
            if normalize:
                tmp_csv_timeslot = csv_timeslot - csv_timeslot_base
            else:
                tmp_csv_timeslot = csv_timeslot

            # If start/stop timeslot parameters are specified, write to output file
            # when timeslots are between selected boundaries
            if (csv_start_timeslot is None) or (tmp_csv_timeslot >= csv_start_timeslot):
                if (csv_stop_timeslot is None) or (csv_stop_timeslot > tmp_csv_timeslot):
                    writer.writerow([tmp_csv_timeslot] + csv_row + [args.label])
                else:
                    break
            csv_timeslot += interval
        else:
            break

    csv_file.close()


# Write data from QeexoV2 CSV format into SDS files
def write_QeexoV2CSV_SDS(index):
    # Write each sensor's data to it's own SDS file named: <sensor>.<recording_id>.sds
    for sensor in sensors:
        filename = f'{sensor}.{index}.sds'
        with open(filename, 'wb') as f:
            for idx, row in csv_data.iterrows():
                start_ts = int(row['timeslot'])
                # Sensor data is a string which is a JSON array containing all of the samples
                # at this 50ms timeslot block
                all_samples = row[sensor]
                data = json.loads(all_samples)
                if len(data)>0:
                    # We have data to write out.
                    ts_step = 50 / float(len(data))
                    cur_ts = float(start_ts)

                    # Write one record (timeslot, data size, binary data) of selected sensor to SDS file
                    for sample in data:
                        f.write(int(cur_ts).to_bytes(4, byteorder='little', signed=False))

                        if (sensor == 'accel') or (sensor == 'gyro') or (sensor == 'magno'):
                            # These are each 3-axes sensors (x,y,z) with int16 (2 byte) values
                            assert(len(sample) == 3)
                            data_size = int(3 * 2)
                            sample_x = int(sample[0])
                            sample_y = int(sample[1])
                            sample_z = int(sample[2])
                            f.write(data_size.to_bytes(4, byteorder='little', signed=False))
                            f.write(sample_x.to_bytes(2, byteorder='little', signed=True))
                            f.write(sample_y.to_bytes(2, byteorder='little', signed=True))
                            f.write(sample_z.to_bytes(2, byteorder='little', signed=True))
                        elif (sensor == 'temperature') or (sensor == 'humidity') or (sensor == 'microphone'):
                            # These are single axes sensors with int16 (2 byte) values
                            assert(len(sample) == 1)
                            data_size = int(1 * 2)
                            sample = int(sample[0])
                            f.write(data_size.to_bytes(4, byteorder='little', signed=False))
                            f.write(sample.to_bytes(2, byteorder='little', signed=True))
                        elif (sensor == 'pressure'):
                            # These are single axis sensors with int32 (4 byte) values
                            assert(len(sample) == 1)
                            data_size = int(1 * 4)
                            sample = int(sample[0])
                            f.write(data_size.to_bytes(4, byteorder='little', signed=True))
                            f.write(sample.to_bytes(4, byteorder='little', signed=True))

                        cur_ts += ts_step


# Create and write WAV file with parameters from metadata file
def write_SDS_AudioWAV(data, audio_meta, sample_frequency):
    raw_data = data["raw_data"]

    # Set audio parameters and write binary data to file
    wave_file.setnchannels(audio_meta["channels"])
    wave_file.setsampwidth(audio_meta["bit-depth"] // 8)
    wave_file.setframerate(sample_frequency)
    wave_file.writeframes(raw_data)
    wave_file.close()


# Convert pixel format string to OpenCV color conversion code
def get_color_conversion(pixel_format):
    conversions = {
        'RAW8' : cv2.COLOR_GRAY2BGR,
        'RGB888': cv2.COLOR_RGB2BGR,
        'RGB565': cv2.COLOR_BGR5652BGR,
        'YUYV': cv2.COLOR_YUV2BGR_YUYV,
        'UYVY': cv2.COLOR_YUV2BGR_UYVY,
        'NV12': cv2.COLOR_YUV2BGR_NV12,
        'NV21': cv2.COLOR_YUV2BGR_NV21,
        'I420': cv2.COLOR_YUV2BGR_I420,
        'YUV444': cv2.COLOR_YUV2BGR,
        'YUV444P': cv2.COLOR_YUV2BGR,
    }
    return conversions.get(pixel_format, None)


# Create and write MP4 video file from SDS recording
def write_SDS_VideoMP4(filename, framerate, data, meta_data):
    global video_writer

    # Extract image metadata from first content item
    if len(meta_data) == 0 or 'image' not in meta_data[0]:
        sys.exit("Error: YAML metadata must contain image information for video conversion")

    video_meta = meta_data[0]['image']
    pixel_format = video_meta['pixel_format']
    width = video_meta['width']
    height = video_meta['height']

    # Determine bytes per frame based on pixel format
    if pixel_format == 'RAW8':
        bytes_per_frame = width * height
        channels = 1
    elif pixel_format == 'RAW10':
        sys.exit(f"Error: Pixel format {pixel_format} not supported for MP4 conversion")
    elif pixel_format == 'RGB565':
        bytes_per_frame = width * height * 2
        channels = 3
    elif pixel_format == 'RGB888':
        bytes_per_frame = width * height * 3
        channels = 3
    elif pixel_format in ['YUYV', 'UYVY']:
        bytes_per_frame = width * height * 2
        channels = 3
    elif pixel_format in ['NV12', 'NV21', 'I420']:
        bytes_per_frame = width * height * 3 // 2
        channels = 3
    elif pixel_format in ['YUV444', 'YUV444P']:
        bytes_per_frame = width * height * 3
        channels = 3
    else:
        sys.exit(f"Error: Unknown pixel format: {pixel_format}")

    # Setup video writer (OpenCV uses BGR color space)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')  # MP4 codec (H.264)
    video_writer = cv2.VideoWriter(f"{filename}.mp4", fourcc, framerate, (width, height))

    if not video_writer.isOpened():
        sys.exit("Error: Could not open video writer")

    # Process each record in the SDS file
    raw_data = data["raw_data"]
    timeslot = data["timeslot"]
    data_size = data["data_size"]

    frame_count = 0
    for idx in range(len(timeslot)):
        frame_size = data_size[idx]

        # Extract frame data
        if len(raw_data) < frame_size:
            print(f"Warning: Insufficient data for frame {idx}")
            break

        frame_data = raw_data[:frame_size]
        raw_data = raw_data[frame_size:]

        # Skip if frame size doesn't match expected size
        if frame_size != bytes_per_frame:
            print(f"Warning: Frame {idx} size mismatch. Expected {bytes_per_frame}, got {frame_size}")
            continue

        # Convert bytes to numpy array
        frame_array = np.frombuffer(frame_data, dtype=np.uint8)

        # Reshape frame based on pixel format
        try:
            if pixel_format == 'RAW8':
                # Grayscale - reshape and convert to BGR
                frame = frame_array.reshape((height, width))
            elif pixel_format == 'RGB565':
                # RGB565 - reshape and convert
                frame = frame_array.reshape((height, width, 2))
            elif pixel_format == 'RGB888':
                # RGB888 - reshape and convert to BGR
                frame = frame_array.reshape((height, width, 3))
            elif pixel_format in ['YUYV', 'UYVY']:
                # YUV422 packed formats
                frame = frame_array.reshape((height, width, 2))
            elif pixel_format in ['NV12', 'NV21']:
                # YUV420 semi-planar formats
                frame = frame_array.reshape((height * 3 // 2, width))
            elif pixel_format == 'I420':
                # YUV420 planar format
                frame = frame_array.reshape((height * 3 // 2, width))
            elif pixel_format in ['YUV444', 'YUV444P']:
                # YUV444 formats
                frame = frame_array.reshape((height, width, 3))
            else:
                print(f"Warning: Unsupported pixel format for frame {idx}: {pixel_format}")
                continue

            # Convert color space to BGR
            color_code = get_color_conversion(pixel_format)
            frame_bgr = cv2.cvtColor(frame, color_code)

            # Write frame to video
            video_writer.write(frame_bgr)
            frame_count += 1

        except Exception as e:
            print(f"Error processing frame {idx}: {e}")
            continue

    # Close video writer
    video_writer.release()
    print(f"Video conversion complete: {frame_count} frames written to {filename}.mp4")


def in_file(in_file):
    global in_extension

    # Check if all input files have a supported file extension
    in_extension.append(in_file.split('.')[-1])
    if in_extension[1:] != in_extension[:-1]:
        sys.exit(f"Input file extensions are not the same: {in_extension}")

    return in_file


def out_file(out_file):
    global out_extension

    # Check if all output files have a supported file extension
    out_extension.append(out_file.split('.')[-1])
    if out_extension[1:] != out_extension[:-1]:
        sys.exit(f"Output file extensions are not the same: {out_extension}")

    return out_file


# Main function
def main():
    global in_extension, out_extension

    in_extension  = []
    out_extension = []

    # Parse arguments
    formatter = lambda prog: argparse.HelpFormatter(prog, max_help_position=60)
    parser = argparse.ArgumentParser(
        description="Convert between SDS files and various file formats",
        epilog="Example: python sds-convert.py audio_wav -i <input_file> -o <output_file> -y <yaml_file>",
        formatter_class=formatter,
        add_help=False)
    parser.add_argument("-h", "--help", action="help", help="Show this help message and exit")
    parser.add_argument("-V", "--version", action="version", help="Show program's version number and exit",
                        version=f"SDS-Convert {SDS_CONVERT_VERSION}")

    subparsers = parser.add_subparsers(
        dest="convert_format",
        metavar="{audio_wav,csv,jsonl,qeexo_v2_csv,video}",
        title="conversion formats",
        description="Choose a format for file conversion",
        help="Use '<format> --help' for format-specific options",
        required=True)

    # Audio WAV
    parser_audio_wav = subparsers.add_parser("audio_wav",
                                             help="Convert SDS file to WAV audio file",
                                             description="Convert SDS file to WAV audio file",
                                             formatter_class=formatter, add_help=False)
    parser_audio_wav_options = parser_audio_wav.add_argument_group("options")
    parser_audio_wav_options.add_argument("-h", "--help", action="help",
                                          help="Show this help message and exit")
    parser_audio_wav_required = parser_audio_wav.add_argument_group("required")
    parser_audio_wav_required.add_argument("-i", dest="in_file", metavar="<input_file>",
                                           help="Input file", type=in_file, required=True)
    parser_audio_wav_required.add_argument("-o", dest="out_file", metavar="<output_file>",
                                           help="Output file", type=out_file, required=True)
    parser_audio_wav_required.add_argument("-y", dest="yaml", metavar="<yaml_file>",
                                           help="YAML metadata file", required=True)

    # CSV
    parser_csv = subparsers.add_parser("csv",
                                       help="Convert SDS file to CSV file",
                                       description="Convert SDS file to CSV file with timeslots and data columns",
                                       formatter_class=formatter, add_help=False)
    # Keep the old command accepted without exposing it in generated help.
    subparsers._name_parser_map["simple_csv"] = parser_csv
    parser_csv_options = parser_csv.add_argument_group("options")
    parser_csv_options.add_argument("-h", "--help", action="help",
                                    help="Show this help message and exit")
    parser_csv_required = parser_csv.add_argument_group("required")
    parser_csv_required.add_argument("-i", dest="in_file", metavar="<input_file>",
                                     help="Input file", type=in_file, required=True)
    parser_csv_required.add_argument("-o", dest="out_file", metavar="<output_file>",
                                     help="Output file", type=out_file, required=True)
    parser_csv_required.add_argument("-y", dest="yaml", metavar="<yaml_file>",
                                     help="YAML metadata file", required=True)
    parser_csv_optional = parser_csv.add_argument_group("optional")
    parser_csv_optional.add_argument("--normalize", dest="normalize",
                                     help="Normalize timeslots so they start with 0", action="store_true")
    parser_csv_optional.add_argument("--start-timeslot", dest="start_timeslot", metavar="<timeslot>",
                                     help="Starting input data timeslot, in seconds (default: %(default)s)",
                                     type=float, default=None)
    parser_csv_optional.add_argument("--stop-timeslot", dest="stop_timeslot", metavar="<timeslot>",
                                     help="Stopping input data timeslot, in seconds (default: %(default)s)",
                                     type=float, default=None)

    # JSONL
    parser_jsonl = subparsers.add_parser("jsonl",
                                         help="Convert SDS file to JSONL file",
                                         description="Convert SDS file to JSONL file with timeslots and data columns",
                                         formatter_class=formatter, add_help=False)
    parser_jsonl_options = parser_jsonl.add_argument_group("options")
    parser_jsonl_options.add_argument("-h", "--help", action="help",
                                      help="Show this help message and exit")
    parser_jsonl_required = parser_jsonl.add_argument_group("required")
    parser_jsonl_required.add_argument("-i", dest="in_file", metavar="<input_file>",
                                       help="Input file", type=in_file, required=True)
    parser_jsonl_required.add_argument("-o", dest="out_file", metavar="<output_file>",
                                       help="Output file", type=out_file, required=True)
    parser_jsonl_required.add_argument("-y", dest="yaml", metavar="<yaml_file>",
                                       help="YAML metadata file", required=True)
    parser_jsonl_optional = parser_jsonl.add_argument_group("optional")
    parser_jsonl_optional.add_argument("--normalize", dest="normalize",
                                       help="Normalize timeslots so they start with 0", action="store_true")
    parser_jsonl_optional.add_argument("--start-timeslot", dest="start_timeslot", metavar="<timeslot>",
                                       help="Starting input data timeslot, in seconds (default: %(default)s)",
                                       type=float, default=None)
    parser_jsonl_optional.add_argument("--stop-timeslot", dest="stop_timeslot", metavar="<timeslot>",
                                       help="Stopping input data timeslot, in seconds (default: %(default)s)",
                                       type=float, default=None)

    # Qeexo V2 CSV
    parser_qeexo_v2_csv = subparsers.add_parser("qeexo_v2_csv",
                                                help="Convert between SDS and Qeexo AutoML V2 CSV files",
                                                description="Convert between SDS and Qeexo AutoML V2 CSV files (supports multiple sensors)",
                                                formatter_class=formatter, add_help=False)
    parser_qeexo_v2_csv_options = parser_qeexo_v2_csv.add_argument_group("options")
    parser_qeexo_v2_csv_options.add_argument("-h", "--help", action="help",
                                             help="Show this help message and exit")
    parser_qeexo_v2_csv_required = parser_qeexo_v2_csv.add_argument_group("required")
    parser_qeexo_v2_csv_required.add_argument("-i", dest="in_file", metavar="<input_file>",
                                              help="Input files", nargs="+", type=in_file, required=True)
    parser_qeexo_v2_csv_required.add_argument("-o", dest="out_file", metavar="<output_file>",
                                              help="Output file", type=out_file, required=True)
    parser_qeexo_v2_csv_optional = parser_qeexo_v2_csv.add_argument_group("optional")
    parser_qeexo_v2_csv_optional.add_argument("-y", dest="yaml", metavar="<yaml_file>",
                                              help="YAML metadata file", nargs="+", default=None)
    parser_qeexo_v2_csv_optional.add_argument("--normalize", dest="normalize",
                                              help="Normalize timeslots so they start with 0", action="store_true")
    parser_qeexo_v2_csv_optional.add_argument("--start-timeslot", dest="start_timeslot", metavar="<timeslot>",
                                              help="Starting input data timeslot, in ms (default: %(default)s)",
                                              type=float, default=None)
    parser_qeexo_v2_csv_optional.add_argument("--stop-timeslot", dest="stop_timeslot", metavar="<timeslot>",
                                              help="Stopping input data timeslot, in ms (default: %(default)s)",
                                              type=float, default=None)
    parser_qeexo_v2_csv_optional.add_argument("--label", dest="label", metavar="'label'",
                                              help="Qeexo class label for sensor data (default: %(default)s)", default=None)
    parser_qeexo_v2_csv_optional.add_argument("--interval", dest="interval", metavar="<interval>",
                                              help="Qeexo timeslot interval, in ms (default: %(default)s)",
                                              type=int, default=50)
    parser_qeexo_v2_csv_optional.add_argument("--sds_index", dest="sds_index", metavar="<sds_index>",
                                              help="SDS file index to write (default: <sensor>.%(default)s.sds)",
                                              type=int, default=0)

    # Video to MP4
    parser_video = subparsers.add_parser("video",
                                         help="Convert SDS file to MP4 video file",
                                         description="Convert SDS file to MP4 video file",
                                         formatter_class=formatter, add_help=False)
    parser_video_options = parser_video.add_argument_group("options")
    parser_video_options.add_argument("-h", "--help", action="help",
                                      help="Show this help message and exit")
    parser_video_required = parser_video.add_argument_group("required")
    parser_video_required.add_argument("-i", dest="in_file", metavar="<input_file>",
                                       help="Input file", type=in_file, required=True)
    parser_video_required.add_argument("-o", dest="out_file", metavar="<output_file>",
                                       help="Output file", type=out_file, required=True)
    parser_video_required.add_argument("-y", dest="yaml", metavar="<yaml_file>",
                                       help="YAML metadata file", required=True)

    # Parse arguments - show help if no arguments provided
    if len(sys.argv) == 1:
        parser.print_help(sys.stderr)
        sys.exit(1)

    args = parser.parse_args()
    if args.convert_format == "simple_csv":
        args.convert_format = "csv"

    if not isinstance(args.in_file, list):
        args.in_file = [args.in_file]
    if not isinstance(args.out_file, list):
        args.out_file = [args.out_file]
    if args.yaml is not None and not isinstance(args.yaml, list):
        args.yaml = [args.yaml]

    # Determine conversion direction
    if 'sds' in in_extension:
        sds_files   = args.in_file
        other_files = args.out_file
        # YAML is always required when converting FROM SDS
        if args.yaml is None:
            sys.exit("YAML file is missing from arguments. [-y <yaml_file>]")
        # Load data from YAML file
        sensor_name = []
        meta_data = {}
        sensor_frequency = {}
        tick_frequency = {}
        for filename in args.yaml:
            try:
                with open(filename, "r") as file:
                    yaml_data = yaml.load(file, Loader=yaml.FullLoader)["sds"]
                    sensor_name.append(yaml_data["name"])
                    sensor_frequency[sensor_name[-1]] = getSampleFrequency(yaml_data)
                    tick_frequency[sensor_name[-1]] = yaml_data.get("tick-frequency", 1000)
                    meta_data[sensor_name[-1]] = {"header": yaml_data.get("header", []), "content": yaml_data["content"]}
            except Exception as e:
                sys.exit(f"Error loading YAML file: {e}")
    elif 'sds' in out_extension:
        other_files = args.in_file
        sds_files   = args.out_file
        # YAML is optional when converting TO SDS with qeexo_v2_csv (CSV to SDS)
        # For other formats, conversion TO SDS is not supported
    else:
        sys.exit("SDS file is missing from arguments.")

    # Load data from SDS file
    if 'sds' in in_extension:
        Record = RecordManager()
        data = {}
        i = 0
        for filename in sds_files:
            try:
                with open(filename, "rb") as file:
                    data[sensor_name[i]] = Record.getData(file)
            except Exception as e:
                sys.exit(f"Error loading SDS file: {e}")
            i += 1

    # CSV
    if "csv" in args.convert_format:
        filename = other_files[0].split('.csv')[0]

        if 'sds' in in_extension:
            if args.convert_format == "qeexo_v2_csv":
                requireValueMetadataMap(meta_data, "Qeexo V2 CSV")
                createCSV(filename)
                # Check if interval is zero
                if args.interval == 0:
                    sys.exit(f"Invalid interval option: {args.interval} ms")
                write_SDS_QeexoV2CSV(args, data, meta_data)
            elif args.convert_format == "csv":
                if (len(args.yaml) > 1) or (len(sds_files) > 1):
                    sys.exit("CSV file format only supports 1 metadata and 1 SDS file")
                requireValueMetadata(meta_data[sensor_name[0]]["content"], "CSV")
                createCSV(filename)
                write_SDS_to_CSV(args, data[sensor_name[0]], meta_data[sensor_name[0]],
                                 sensor_frequency[sensor_name[0]], tick_frequency[sensor_name[0]])
        else:
            readCSV(filename)

            if args.convert_format == "qeexo_v2_csv":
                write_QeexoV2CSV_SDS(args.sds_index)
            elif args.convert_format == "csv":
                sys.exit('CSV to SDS conversion is not supported.')

    # JSONL
    if args.convert_format == "jsonl":
        if 'sds' in in_extension:
            filename = other_files[0].split('.jsonl')[0]
            if (len(args.yaml) > 1) or (len(sds_files) > 1):
                sys.exit("JSONL file format only supports 1 metadata and 1 SDS file")
            requireValueMetadata(meta_data[sensor_name[0]]["content"], "JSONL")
            createJSONL(filename)
            write_SDS_to_JSONL(args, data[sensor_name[0]], meta_data[sensor_name[0]],
                               sensor_frequency[sensor_name[0]], tick_frequency[sensor_name[0]])

    # WAV
    elif "wav" in args.convert_format:
        if 'sds' in in_extension:
            filename = other_files[0].split('.wav')[0]

            if args.convert_format == "audio_wav":
                # Only used for one sensor
                if (len(args.yaml) > 1) or (len(sds_files) > 1):
                    sys.exit("Audio WAV file format only supports 1 metadata and 1 SDS file")
                audio_meta, sample_frequency = getAudioMetadata(meta_data[sensor_name[0]]["content"], sensor_frequency[sensor_name[0]])
                createWAV(filename)
                write_SDS_AudioWAV(data[sensor_name[0]], audio_meta, sample_frequency)
        else:
            sys.exit('WAV to SDS conversion is not supported.')

    # Video
    elif "video" in args.convert_format:
        if 'sds' in in_extension:
            filename = other_files[0].split('.mp4')[0]

            if args.convert_format == "video":
                # Only used for one sensor/video stream
                if (len(args.yaml) > 1) or (len(sds_files) > 1):
                    sys.exit("Video MP4 file format only supports 1 metadata and 1 SDS file")
                sample_frequency = requireSampleFrequency(sensor_frequency[sensor_name[0]], "Video MP4")
                write_SDS_VideoMP4(filename, sample_frequency, data[sensor_name[0]], meta_data[sensor_name[0]]["content"])
        else:
            sys.exit('MP4 to SDS conversion is not supported.')


if __name__ == "__main__":
    main()
