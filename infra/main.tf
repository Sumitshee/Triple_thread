# Values shared by the other .tf files.
data "aws_caller_identity" "current" {}

locals {
  account_id    = data.aws_caller_identity.current.account_id
  bucket_name   = "${var.project_name}-lake-${local.account_id}" # bucket names are global, so add the account
  glue_database = "abc_motors"

  # AWS publishes pandas + pyarrow + awswrangler as a ready-made layer. We package only our own code.
  pandas_layer_arn = "arn:aws:lambda:${var.aws_region}:336392948345:layer:AWSSDKPandas-Python312:${var.pandas_layer_version}"
}
