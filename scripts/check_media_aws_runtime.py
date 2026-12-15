"""Exercise HAP accessory creation, PyAV encoding and AWS signing without credentials."""
from io import BytesIO

import av
import boto3
import numpy as np
from pyhap.accessory import Accessory
from pyhap.accessory_driver import AccessoryDriver
from botocore.stub import Stubber

driver = AccessoryDriver(port=0)
accessory = Accessory(driver, "Omni test")
accessory.add_preload_service("Switch")
assert accessory.services

buffer = BytesIO()
with av.open(buffer, mode="w", format="mp4") as output:
    stream = output.add_stream("libx264", rate=10)
    stream.codec_context.width = 64
    stream.codec_context.height = 64
    stream.codec_context.pix_fmt = "yuv420p"
    frame = av.VideoFrame.from_ndarray(np.zeros((64, 64, 3), dtype=np.uint8), format="rgb24")
    for packet in stream.encode(frame):
        output.mux(packet)
    for packet in stream.encode():
        output.mux(packet)
buffer.seek(0)
with av.open(buffer) as source:
    assert next(source.decode(video=0)).width == 64

client = boto3.client("sts", region_name="us-east-1", aws_access_key_id="test",
                      aws_secret_access_key="test")
with Stubber(client) as stub:
    stub.add_response("get_caller_identity", {"Account": "123456789012"})
    assert client.get_caller_identity()["Account"] == "123456789012"
assert "X-Amz-Signature" in client.generate_presigned_url("get_caller_identity")
print("HAP, PyAV H.264 and AWS signing smoke checks passed")
