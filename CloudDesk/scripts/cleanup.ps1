param([string]$Stage='dev',[string]$Region='us-east-1')
$ErrorActionPreference='Stop'
$account = aws sts get-caller-identity --query Account --output text
if ($LASTEXITCODE) { throw 'AWS identity failed' }
$bucket = "clouddesk-$Stage-$account-$Region"
if ((Read-Host "Type DELETE to empty $bucket and remove the stack") -ne 'DELETE') { exit }
aws s3 rm "s3://$bucket" --recursive --region $Region
if ($LASTEXITCODE) { throw 'Bucket emptying failed' }
if (-not $env:NOTIFY_EMAIL) { $env:NOTIFY_EMAIL = Read-Host 'Original notification email' }
npx serverless remove --stage $Stage --region $Region
if ($LASTEXITCODE) { throw 'Stack removal failed' }
aws ssm delete-parameter --name "/clouddesk/$Stage/api-token" --region $Region
if ($LASTEXITCODE) { throw 'Parameter removal failed' }
Write-Host 'Check CloudFormation, S3, SSM and CloudWatch for remaining resources.'
