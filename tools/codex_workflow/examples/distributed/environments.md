# Fulfillment rehearsal

Start two disposable databases and a private test broker. Isolate queue names per run.
Wait for readiness, initialize fixtures and start the worker before the publisher.
Stop only the local worker for the retry drill. Observe queue depth and shipment count.
Restart the worker and verify recovery without touching another run's fixtures.
