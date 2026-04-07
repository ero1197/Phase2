"""
Pub/Sub utilities shared across all NGSIM Phase 2 microservices.
Follows the producer/consumer pattern from Milestone 1 and the
message-filtering pattern from Milestone 4.
"""
import json
import base64
import numpy as np
from google.cloud import pubsub_v1
from shared.config import GCP_PROJECT


_publisher = None


class NumpyEncoder(json.JSONEncoder):
    """Handle numpy int64/float64 that pandas DataFrames produce."""
    def default(self, obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


def get_publisher():
    global _publisher
    if _publisher is None:
        _publisher = pubsub_v1.PublisherClient()
    return _publisher


def publish_message(topic_name: str, data: dict, attributes: dict | None = None):
    """Publish a JSON-serialised message to a Pub/Sub topic.

    Parameters
    ----------
    topic_name : str
        Short topic name (not full path).
    data : dict
        Payload - will be JSON-encoded and base64-wrapped by Pub/Sub.
    attributes : dict, optional
        String key-value pairs attached as message attributes.
        Used for subscription filtering (MS4 pattern).
    """
    publisher = get_publisher()
    topic_path = publisher.topic_path(GCP_PROJECT, topic_name)
    message_bytes = json.dumps(data, cls=NumpyEncoder).encode("utf-8")

    future = publisher.publish(
        topic_path,
        data=message_bytes,
        **(attributes or {}),
    )
    return future.result()


def parse_pubsub_envelope(envelope: dict) -> tuple[dict, dict]:
    """Parse an incoming Cloud Run Pub/Sub push envelope.

    Returns
    -------
    data : dict
        Decoded JSON payload.
    attributes : dict
        Message attributes (used for routing / filtering).
    """
    pubsub_message = envelope.get("message", {})
    raw = pubsub_message.get("data", "")

    if raw:
        data = json.loads(base64.b64decode(raw).decode("utf-8"))
    else:
        data = {}

    attributes = pubsub_message.get("attributes", {})
    return data, attributes
