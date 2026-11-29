"""Local WebRTC media integration test using a synthetic camera."""

import asyncio
import time

import av
import cv2
import numpy as np
from aiortc import RTCConfiguration, RTCPeerConnection, VideoStreamTrack

import multimedia.webrtc_receiver as receiver_module
from multimedia.webrtc_receiver import WebRTCReceiver


class SyntheticVideoTrack(VideoStreamTrack):
    """Generate video frames to simulate a mobile camera."""

    async def recv(self):
        pts, time_base = await self.next_timestamp()
        image = np.zeros((240, 320, 3), dtype=np.uint8)
        image[:, :, 1] = 180
        frame = av.VideoFrame.from_ndarray(image, format="bgr24")
        frame.pts = pts
        frame.time_base = time_base
        return frame


def test_webrtc_receives_preview_without_saving_background_frames(monkeypatch):
    """Verify preview continues updating while question snapshots are handled."""

    async def run_test():
        receiver = WebRTCReceiver()
        sender = RTCPeerConnection(
            configuration=RTCConfiguration(iceServers=[])
        )

        monkeypatch.setattr(
            receiver_module,
            "build_rtc_configuration",
            lambda: RTCConfiguration(iceServers=[]),
        )

        state = None
        viewer_queue = None

        try:
            state = await receiver.create_stream(
                session_id=999999,
                owner_user_id=1,
            )
            viewer_queue = await receiver.add_viewer(999999)
            sender.addTrack(SyntheticVideoTrack())

            offer = await sender.createOffer()
            await sender.setLocalDescription(offer)
            await state.peer.setRemoteDescription(sender.localDescription)

            answer = await state.peer.createAnswer()
            await state.peer.setLocalDescription(answer)
            await sender.setRemoteDescription(state.peer.localDescription)

            jpeg_bytes = await asyncio.wait_for(
                viewer_queue.get(),
                timeout=15,
            )

            assert isinstance(jpeg_bytes, bytes)
            assert jpeg_bytes.startswith(b"\xff\xd8")

            async def wait_for_received_frame():
                while state.received_frames == 0:
                    await asyncio.sleep(0.05)

            await asyncio.wait_for(wait_for_received_frame(), timeout=10)

            decoded_image = cv2.imdecode(
                np.frombuffer(jpeg_bytes, dtype=np.uint8),
                cv2.IMREAD_COLOR,
            )
            assert decoded_image is not None
            assert decoded_image.shape[:2] == (240, 320)
            assert state.received_frames > 0
            assert state.saved_frames == 0

            snapshot = receiver.get_question_snapshot(999999)
            assert isinstance(snapshot, bytes)
            assert snapshot.startswith(b"\xff\xd8")
            assert snapshot == state.latest_jpeg

            # The saved counter changes only after the question route persists
            # the selected snapshot as evidence for a specific question.
            receiver.record_question_frame_saved(999999, 123)
            assert state.saved_frames == 1
            assert state.last_frame_id == 123

            state.last_frame_at = time.time() - 10
            assert receiver.get_question_snapshot(999999) is None

            # A question snapshot must not stop the independent live preview.
            while not viewer_queue.empty():
                viewer_queue.get_nowait()
            received_before = state.received_frames
            next_preview = await asyncio.wait_for(
                viewer_queue.get(),
                timeout=10,
            )
            assert next_preview.startswith(b"\xff\xd8")
            assert state.received_frames > received_before
            assert receiver.get_question_snapshot(999999) is not None

        finally:
            if viewer_queue is not None:
                await receiver.remove_viewer(999999, viewer_queue)
            await receiver.close_all()
            await sender.close()

    asyncio.run(run_test())
