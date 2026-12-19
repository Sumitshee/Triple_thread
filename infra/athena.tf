resource "aws_glue_catalog_database" "lake" {
  name = local.glue_database
}

resource "aws_athena_workgroup" "lake" {
  name          = var.project_name
  force_destroy = true

  configuration {
    enforce_workgroup_configuration = true
    bytes_scanned_cutoff_per_query  = 1073741824 # cost guard: a query that scans over 1 GB is stopped

    result_configuration {
      output_location = "s3://${aws_s3_bucket.lake.bucket}/athena-results/"
      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }
}
