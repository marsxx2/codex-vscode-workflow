# Fulfillment compatibility

Exercise v1 producer with v2 worker, then v2 producer with v2 worker. A v1 worker cannot
read v2 messages. Upgrade the reader first and rehearse reverting the producer while the
new reader drains v2 messages. Prevent worker rollback until no incompatible payload remains.
