resource "aws_ses_email_identity" "sender" {
  email = var.sender_email
}

resource "aws_ses_email_identity" "recipients" {
  for_each = setsubtract(var.ses_recipient_emails, toset([var.sender_email]))
  email    = each.value
}
