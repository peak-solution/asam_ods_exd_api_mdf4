import logging
import pathlib
import tempfile
import unittest
from importlib.metadata import PackageNotFoundError, version

import numpy as np
from asammdf import MDF, Signal
from asammdf.blocks.v4_blocks import ChannelConversion
from google.protobuf.json_format import MessageToJson
from ods_exd_api_box import ExternalDataReader, FileHandlerRegistry, exd_api, ods

import asam_ods_exd_api_mdf4
from asam_ods_exd_api_mdf4 import ExternalDataFile

# pylint: disable=E1101


class TestStringMethods(unittest.TestCase):
    log = logging.getLogger(__name__)

    def setUp(self):
        """Register ExternalDataFile handler before each test."""
        FileHandlerRegistry.register(file_type_name="test", factory=ExternalDataFile)

    def _get_example_file_path(self, file_name):
        example_file_path = pathlib.Path.joinpath(pathlib.Path(__file__).parent.resolve(), "..", "data", file_name)
        return pathlib.Path(example_file_path).absolute().as_uri()

    def test_open(self):
        service = ExternalDataReader()
        handle = service.Open(exd_api.Identifier(url=self._get_example_file_path("simple.mf4"), parameters=""), None)
        try:
            pass
        finally:
            service.Close(handle, None)

    def test_structure(self):
        service = ExternalDataReader()
        handle = service.Open(exd_api.Identifier(url=self._get_example_file_path("simple.mf4"), parameters=""), None)
        try:
            structure = service.GetStructure(exd_api.StructureRequest(handle=handle), None)
            self.assertEqual(structure.name, "simple.mf4")
            self.assertEqual(len(structure.groups), 1)
            self.assertEqual(structure.groups[0].number_of_rows, 563)
            self.assertEqual(len(structure.groups[0].channels), 10)
            self.assertEqual(structure.groups[0].id, 0)
            self.log.info(MessageToJson(structure))
            self.assertEqual(structure.groups[0].channels[0].id, 0)
        finally:
            service.Close(handle, None)

    def test_get_values(self):
        service = ExternalDataReader()
        handle = service.Open(exd_api.Identifier(url=self._get_example_file_path("simple.mf4"), parameters=""), None)
        try:
            values = service.GetValues(
                exd_api.ValuesRequest(handle=handle, group_id=0, channel_ids=[0, 1, 2, 3], start=0, limit=4),
                None,  #
            )
            self.assertEqual(values.id, 0)
            self.assertEqual(len(values.channels), 4)
            self.assertEqual(values.channels[0].id, 0)
            self.assertEqual(values.channels[1].id, 1)
            self.log.info(MessageToJson(values))

            self.assertEqual(values.channels[0].values.data_type, ods.DataTypeEnum.DT_DOUBLE)
            self.assertSequenceEqual(
                values.channels[0].values.double_array.values, [0.0, 17905500.0, 30515300.0, 48317800.0]
            )
            self.assertEqual(values.channels[1].values.data_type, ods.DataTypeEnum.DT_LONGLONG)
            self.assertSequenceEqual(
                values.channels[1].values.longlong_array.values,
                [1686082945335777300, 1686082945353682800, 1686082945366292600, 1686082945384095100],
            )

        finally:
            service.Close(handle, None)

    def test_chunked_values_match_full_read_for_converted_master(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = pathlib.Path(tmp_dir) / "converted_virtual_master.mf4"
            row_count = 101
            with MDF(version="4.10") as mdf:
                mdf.append(
                    [
                        Signal(
                            samples=np.arange(row_count, dtype=np.int32),
                            timestamps=np.arange(row_count, dtype=np.float64),
                            name="value",
                        )
                    ]
                )
                master = mdf.groups[0].channels[0]
                master.channel_type = 3
                master.data_type = 0
                master.bit_count = 0
                master.byte_offset = 0
                master.conversion = ChannelConversion(conversion_type=1, a=0.03, b=0.0)
                mdf.save(file_path, overwrite=True)

            service = ExternalDataReader()
            handle = service.Open(exd_api.Identifier(url=file_path.resolve().as_uri(), parameters=""), None)
            try:
                structure = service.GetStructure(exd_api.StructureRequest(handle=handle), None)
                group = structure.groups[0]
                channel_ids = [channel.id for channel in group.channels]
                full = service.GetValues(
                    exd_api.ValuesRequest(
                        handle=handle,
                        group_id=group.id,
                        channel_ids=channel_ids,
                        start=0,
                        limit=group.number_of_rows,
                    ),
                    None,
                )

                chunked = [[] for _ in channel_ids]
                for start in range(0, group.number_of_rows, 7):
                    values = service.GetValues(
                        exd_api.ValuesRequest(
                            handle=handle,
                            group_id=group.id,
                            channel_ids=channel_ids,
                            start=start,
                            limit=7,
                        ),
                        None,
                    )
                    for index, channel in enumerate(values.channels):
                        chunked[index].extend(channel.values.double_array.values)

                for index, channel in enumerate(full.channels):
                    self.assertSequenceEqual(chunked[index], channel.values.double_array.values)
            finally:
                service.Close(handle, None)


class TestPackageVersion(unittest.TestCase):
    def test_version_matches_installed_package(self):
        try:
            expected = version("asam-ods-exd-api-mdf4")
        except PackageNotFoundError:
            expected = "0.0.0"

        self.assertEqual(asam_ods_exd_api_mdf4.__version__, expected)
