# OrderConfirmed v2

Example payload {"id":"evt-7","orderId":"ord-7","version":2,"region":"north"}.
Version 1 omits region. The producer may retry. The worker uses a durable unique order ID
for a single shipment, retains the event ID for tracing and acknowledges after commit.
Reject invalid IDs into an isolated error queue with no shipment. Use synthetic events.
