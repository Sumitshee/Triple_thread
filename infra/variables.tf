# Settings you can change. Every one has a default, so no .tfvars file is needed.

variable "project_name" {
  description = "Prefix for the name of every resource."
  type        = string
  default     = "abc-motors"
}

variable "aws_region" {
  description = "AWS region (ap-south-1 = Mumbai)."
  type        = string
  default     = "ap-south-1"
}

variable "pandas_layer_version" {
  description = "Version of the AWS-managed layer AWSSDKPandas-Python312."
  type        = number
  default     = 32
}

variable "alarm_email" {
  description = "Optional email address for the alarm. Empty = no email."
  type        = string
  default     = ""
}
