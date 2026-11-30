import unittest
from pathlib import Path

import numpy as np
from asammdf import MDF


class TestAsammdfReader(unittest.TestCase):
    @staticmethod
    def _example_path(*parts: str) -> Path:
        return Path(__file__).resolve().parents[1] / "data" / "examples" / Path(*parts)

    def test_chunked_select_matches_full_read(self):
        example_files = [
            self._example_path("all_datatypes_test.mf4"),
            self._example_path("asammdf_dimensional_demo.mf4"),
            self._example_path("mdf4_demo_no_arrays.mf4"),
            self._example_path("PartialConversionValueRange2TextRational.mf4"),
            Path(__file__).resolve().parents[1] / "data" / "simple.mf4",
        ]
        for file_path in example_files:
            with self.subTest(file=file_path.name), MDF(file_path) as mdf:
                for group_index, group in enumerate(mdf.groups):
                    channels = [(None, group_index, channel_index) for channel_index in range(len(group.channels))]
                    expected = mdf.select(channels, raw=True, copy_master=False)
                    self._assert_chunked_select_matches(
                        mdf,
                        channels,
                        group.channel_group.cycles_nr,
                        expected,
                    )

    def _assert_chunked_select_matches(
        self,
        mdf: MDF,
        channels: list[tuple[None, int, int]],
        row_count: int,
        expected: list,
    ) -> None:
        sample_parts: list[list[np.ndarray]] = [[] for _ in expected]
        timestamp_parts: list[list[np.ndarray]] = [[] for _ in expected]
        chunk_size = 7

        for record_offset in range(0, row_count, chunk_size):
            chunk = mdf.select(
                channels,
                raw=True,
                record_offset=record_offset,
                record_count=chunk_size,
                copy_master=False,
            )
            self.assertEqual(len(chunk), len(expected))
            for signal_index, signal in enumerate(chunk):
                sample_parts[signal_index].append(signal.samples)
                timestamp_parts[signal_index].append(signal.timestamps)

        for signal_index, signal in enumerate(expected):
            with self.subTest(channel=signal.name):
                np.testing.assert_array_equal(
                    np.concatenate(sample_parts[signal_index]),
                    signal.samples,
                )
                np.testing.assert_array_equal(
                    np.concatenate(timestamp_parts[signal_index]),
                    signal.timestamps,
                )

    def test_cn_type(self):
        main_file_path = Path.joinpath(Path(__file__).parent.resolve(), "..", "data", "simple.mf4")

        with MDF(main_file_path) as mdf:
            for group in mdf.groups:
                for channel in group.channels:
                    self.assertIsNotNone(channel.name)
                    self.assertIsNotNone(channel.unit)

                    cn_type = channel.channel_type
                    print(f"Channel: {channel.name}, Type: {cn_type}")

                    assert (channel.name == "time" and cn_type == 2) or cn_type != 2

    def test_partial_string_mapping(self):
        main_file_path = Path.joinpath(
            Path(__file__).parent.resolve(), "..", "data", "examples", "PartialConversionValueRange2TextRational.mf4"
        )

        with MDF(main_file_path) as mdf:
            data = mdf.select(
                [(None, 0, channel_id) for channel_id in [0]],
                raw=False,
                ignore_value2text_conversions=False,
                record_offset=0,
                record_count=500,
                copy_master=False,
            )
            for signal_index, signal in enumerate(data, start=0):
                section = signal.samples
                print(f"***** {signal_index} {signal.name} *****")
                print(section)

            data2 = mdf.select(
                [(None, 0, channel_id) for channel_id in [0]],
                raw=False,
                ignore_value2text_conversions=False,
                record_offset=80,
                record_count=20,
                copy_master=False,
            )
            for signal_index, signal in enumerate(data2, start=0):
                section = signal.samples
                print(f"***** {signal_index} {signal.name} *****")
                print(section)

            data3 = mdf.select(
                [(None, 0, channel_id) for channel_id in [0]],
                raw=False,
                ignore_value2text_conversions=True,
                record_offset=80,
                record_count=20,
                copy_master=False,
            )
            for signal_index, signal in enumerate(data3, start=0):
                section = signal.samples
                print(f"***** {signal_index} {signal.name} *****")
                print(section)

            data4 = mdf.select(
                [(None, 0, channel_id) for channel_id in [0]],
                raw=True,
                ignore_value2text_conversions=False,
                record_offset=80,
                record_count=20,
                copy_master=False,
            )
            for signal_index, signal in enumerate(data4, start=0):
                section = signal.samples
                print(f"***** {signal_index} {signal.name} *****")
                print(section)

    def test_partial_string_demo(self):
        main_file_path = Path.joinpath(
            Path(__file__).parent.resolve(), "..", "data", "examples", "mdf4_demo_no_arrays.mf4"
        )

        with MDF(main_file_path) as mdf:
            for signal_index, signal in enumerate(
                mdf.select(
                    [(None, 0, channel_id) for channel_id in [8, 9, 10]],
                    raw=False,
                    ignore_value2text_conversions=False,
                    record_offset=0,
                    record_count=40,
                    copy_master=False,
                ),
                start=0,
            ):
                print(f"***** {signal_index} {signal.name} *****\n{signal.samples}")

            for signal_index, signal in enumerate(
                mdf.select(
                    [(None, 0, channel_id) for channel_id in [8, 9, 10]],
                    raw=False,
                    ignore_value2text_conversions=True,
                    record_offset=0,
                    record_count=40,
                    copy_master=False,
                ),
                start=0,
            ):
                print(f"***** {signal_index} {signal.name} *****\n{signal.samples}")
