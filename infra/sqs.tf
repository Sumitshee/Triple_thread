# Batches that failed twice wait here for 14 days, so we can look at them and send them again.
resource "aws_sqs_queue" "dlq" {
  name                      = "${var.project_name}-batches-dlq"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "batches" {
  name                       = "${var.project_name}-batches"
  visibility_timeout_seconds = 180 # longer than the Lambda timeout (120 s)

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = 2
  })
}

# Only our own bucket may send messages to the queue.
resource "aws_sqs_queue_policy" "allow_s3" {
  queue_url = aws_sqs_queue.batches.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "AllowOurBucket"
      Effect    = "Allow"
      Principal = { Service = "s3.amazonaws.com" }
      Action    = "sqs:SendMessage"
      Resource  = aws_sqs_queue.batches.arn
      Condition = {
        ArnEquals    = { "aws:SourceArn" = aws_s3_bucket.lake.arn }
        StringEquals = { "aws:SourceAccount" = local.account_id }
      }
    }]
  })
}
