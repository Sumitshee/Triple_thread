# The scripts read these values with `terraform output`.
output "region" {
  value = var.aws_region
}

output "bucket" {
  value = aws_s3_bucket.lake.bucket
}

output "database" {
  value = aws_glue_catalog_database.lake.name
}

output "workgroup" {
  value = aws_athena_workgroup.lake.name
}

output "dlq_url" {
  value = aws_sqs_queue.dlq.id
}
