# One role for the Lambda. It may touch only our bucket, our Glue database, our queue and its own logs.
resource "aws_iam_role" "run_load" {
  name = "${var.project_name}-run-load-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

data "aws_iam_policy_document" "run_load" {
  # The company's files are read-only: the Lambda can never change them.
  statement {
    sid       = "ReadLanding"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.lake.arn}/landing/*"]
  }

  statement {
    sid     = "WriteLayers"
    actions = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = [for folder in ["bronze", "silver", "gold", "ops"] :
    "${aws_s3_bucket.lake.arn}/${folder}/*"]
  }

  # No prefix condition here on purpose: without plain ListBucket, S3 answers "access denied"
  # instead of "not found" for a missing file, and the very first run would fail.
  statement {
    sid       = "ListBucket"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.lake.arn]
  }

  statement {
    sid = "RegisterTables"
    actions = [
      "glue:GetDatabase", "glue:GetTable", "glue:GetTables",
      "glue:CreateTable", "glue:UpdateTable", "glue:DeleteTable",
      "glue:GetPartition", "glue:GetPartitions", "glue:CreatePartition", "glue:BatchCreatePartition",
      "glue:UpdatePartition", "glue:BatchUpdatePartition", "glue:DeletePartition", "glue:BatchDeletePartition",
    ]
    resources = [
      "arn:aws:glue:${var.aws_region}:${local.account_id}:catalog",
      "arn:aws:glue:${var.aws_region}:${local.account_id}:database/${local.glue_database}",
      "arn:aws:glue:${var.aws_region}:${local.account_id}:table/${local.glue_database}/*",
    ]
  }

  statement {
    sid       = "ReadQueue"
    actions   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
    resources = [aws_sqs_queue.batches.arn]
  }

  statement {
    sid       = "WriteLogs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.run_load.arn}:*"]
  }
}

resource "aws_iam_role_policy" "run_load" {
  name   = "${var.project_name}-run-load-policy"
  role   = aws_iam_role.run_load.id
  policy = data.aws_iam_policy_document.run_load.json
}
