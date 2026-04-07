#!/usr/bin/env python3
"""
Create Pub/Sub topics and subscriptions for the NGSIM Phase 2
microservices architecture.

Run once before deploying:
    python setup_pubsub.py

Topics
------
- ngsim-windows   : preprocessing → all three detector services
- ngsim-results   : detector services → results aggregator

Subscriptions (push endpoints set by deploy_all.sh after deployment)
---------------------------------------------------------------------
- ngsim-congestion-sub      (on ngsim-windows)
- ngsim-lane-change-sub     (on ngsim-windows)
- ngsim-car-following-sub   (on ngsim-windows)
- ngsim-results-sub         (on ngsim-results)
"""
from google.cloud import pubsub_v1
from shared.config import (
    GCP_PROJECT,
    TOPIC_WINDOWS,
    TOPIC_RESULTS,
    SUB_CONGESTION,
    SUB_LANE_CHANGE,
    SUB_CAR_FOLLOWING,
    SUB_RESULTS,
)


def create_topic(publisher, name: str):
    path = publisher.topic_path(GCP_PROJECT, name)
    try:
        publisher.create_topic(request={"name": path})
        print(f"  Created topic: {name}")
    except Exception as exc:
        print(f"  Topic {name} exists or error: {exc}")


def create_subscription(subscriber, publisher, sub_name: str, topic_name: str):
    sub_path = subscriber.subscription_path(GCP_PROJECT, sub_name)
    topic_path = publisher.topic_path(GCP_PROJECT, topic_name)
    try:
        subscriber.create_subscription(
            request={
                "name": sub_path,
                "topic": topic_path,
                "ack_deadline_seconds": 600,
            }
        )
        print(f"  Created subscription: {sub_name} → {topic_name}")
    except Exception as exc:
        print(f"  Subscription {sub_name} exists or error: {exc}")


def main():
    publisher = pubsub_v1.PublisherClient()
    subscriber = pubsub_v1.SubscriberClient()

    print("Creating topics...")
    create_topic(publisher, TOPIC_WINDOWS)
    create_topic(publisher, TOPIC_RESULTS)

    print("Creating subscriptions...")
    # Each detector gets its own subscription on the windows topic
    # so messages fan out to all three services in parallel.
    create_subscription(subscriber, publisher, SUB_CONGESTION, TOPIC_WINDOWS)
    create_subscription(subscriber, publisher, SUB_LANE_CHANGE, TOPIC_WINDOWS)
    create_subscription(subscriber, publisher, SUB_CAR_FOLLOWING, TOPIC_WINDOWS)
    # Results aggregator
    create_subscription(subscriber, publisher, SUB_RESULTS, TOPIC_RESULTS)

    print("\nDone.  Run deploy_all.sh next to wire push endpoints.")


if __name__ == "__main__":
    main()
