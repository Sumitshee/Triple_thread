# Zips src/. Terraform deploys again when any file changes.
data "archive_file" "code" {
  type        = "zip"
  source_dir  = "${path.module}/../src"
  output_path = "${path.module}/build/code.zip"
  excludes    = ["**/__pycache__/**"]
}

resource "aws_cloudwatch_log_group" "run_load" {
  name              = "/aws/lambda/${var.project_name}-run-load"
  retention_in_days = 14
}

# One Lambda runs bronze -> silver -> gold -> reconciliation.
resource "aws_lambda_function" "run_load" {
  function_name    = "${var.project_name}-run-load"
  role             = aws_iam_role.run_load.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.code.output_path
  source_code_hash = data.archive_file.code.output_base64sha256
  layers           = [local.pandas_layer_arn]
  memory_size      = 1536
  timeout          = 120

  environment {
    variables = {
      LAKE_BUCKET   = aws_s3_bucket.lake.bucket
      GLUE_DATABASE = local.glue_database
    }
  }

  depends_on = [aws_cloudwatch_log_group.run_load, aws_iam_role_policy.run_load]
}

# One message (one batch) per run.
resource "aws_lambda_event_source_mapping" "batches" {
  event_source_arn = aws_sqs_queue.batches.arn
  function_name    = aws_lambda_function.run_load.arn
  batch_size       = 1
}
