"""Chipset-neutral seam for FlashKit's multi-chipset support.

FlashKit began as a MediaTek-only tool. To support other families (Qualcomm
next), device *detection* is shared here, and each family plugs in its own
backend. See :mod:`flashkit.chipset.registry`.
"""
