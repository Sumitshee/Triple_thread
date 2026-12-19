# Which Terraform and provider versions this project needs.
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    # "archive" zips our Python code so Lambda can run it.
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

# No access keys here. Terraform uses the AWS CLI profile on your laptop
# (set with `aws configure --profile ...` and `export AWS_PROFILE=...`).
provider "aws" {
  region = var.aws_region

  # Every resource gets these tags, so the bill and console are easy to filter.
  default_tags {
    tags = {
      Project   = var.project_name
      ManagedBy = "terraform"
    }
  }
}
