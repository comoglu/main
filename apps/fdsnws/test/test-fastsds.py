#!/usr/bin/env python3

import os
import sys
import tempfile
import unittest

from datetime import datetime, timedelta
from io import BytesIO

from seiscomp import mseedlite
from seiscomp.fdsnws.fastsds import SDS


###############################################################################
class TestFastSDS(unittest.TestCase):
    # --------------------------------------------------------------------------
    def setUp(self):
        dataFile = os.path.join(
            os.environ["SEISCOMP_ROOT"], "results", "dataselect-6.mseed"
        )
        with open(dataFile, "rb") as f:
            self.data = f.read()

        self.rec = mseedlite.Record(BytesIO(self.data))
        self.tmp = tempfile.TemporaryDirectory()

    # --------------------------------------------------------------------------
    def tearDown(self):
        self.tmp.cleanup()

    # --------------------------------------------------------------------------
    def query(self, data, start, end):
        r = self.rec
        day = r.begin_time
        path = os.path.join(self.tmp.name, str(day.year), r.net, r.sta, f"{r.cha}.D")
        os.makedirs(path, exist_ok=True)
        name = f"{r.net}.{r.sta}.{r.loc}.{r.cha}.D.{day.strftime('%Y.%j')}"
        with open(os.path.join(path, name), "wb") as f:
            f.write(data)

        sds = SDS(self.tmp.name)
        return b"".join(sds.getRawBytes(start, end, r.net, r.sta, r.loc, r.cha, 65536))

    # --------------------------------------------------------------------------
    def testSingleRecord(self):
        single = self.data[: self.rec.size]
        begin = self.rec.begin_time
        end = self.rec.end_time
        mid = begin + (end - begin) / 2
        minute = timedelta(minutes=1)
        quarter = (end - begin) / 4

        # Time windows which intersect the record
        for start, stop in (
            (begin - minute, end + minute),
            (mid, end + minute),
            (begin - minute, mid),
            (mid - quarter, mid + quarter),
            (begin, end),
        ):
            self.assertEqual(self.query(single, start, stop), single, (start, stop))

        # Time windows before and after the record
        for start, stop in (
            (begin - 2 * minute, begin - minute),
            (begin - minute, begin),
            (end, end + minute),
            (end + minute, end + 2 * minute),
        ):
            self.assertEqual(self.query(single, start, stop), b"", (start, stop))

    # --------------------------------------------------------------------------
    def testMultipleRecords(self):
        begin = self.rec.begin_time
        day = datetime(begin.year, begin.month, begin.day)
        self.assertGreater(len(self.data), self.rec.size)
        self.assertEqual(
            self.query(self.data, day, day + timedelta(days=1)), self.data
        )


# ------------------------------------------------------------------------------
if __name__ == "__main__":
    sys.exit(unittest.main())


# vim: ts=4 et tw=88
