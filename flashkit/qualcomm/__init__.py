"""Qualcomm EDL (Sahara + Firehose) support for FlashKit.

Work in progress. The protocol code in this package is a Python port of the
official Qualcomm ``qdl`` tool (https://github.com/qualcomm/qdl), which is
BSD-3-Clause licensed:

    Copyright (c) 2016-2017, Linaro Ltd.
    Copyright (c) 2016, Bjorn Andersson <bjorn@kryo.se>

The full license is in ``THIRD_PARTY_NOTICES.md`` in this package. FlashKit as a
whole is GPLv3; the BSD-3-Clause notice is retained for the ported portions, as
BSD-3-Clause permits.

Flashing a Qualcomm device in EDL mode requires a signed Firehose programmer
(.mbn/.elf) for that specific device, which the user supplies; the tool cannot
bypass secure boot.
"""
