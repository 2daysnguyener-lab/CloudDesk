param([string]$Stage='dev',[string]$Region='us-east-1')
$ErrorActionPreference='Stop'
$secret = Read-Host 'Enter a long random API token' -AsSecureString
$plain = [System.Net.NetworkCredential]::new('', $secret).Password
if ($plain.Length -lt 24) { throw 'Use at least 24 characters' }
aws ssm put-parameter --name "/clouddesk/$Stage/api-token" --type SecureString --value $plain --region $Region
if ($LASTEXITCODE) { throw 'SSM setup failed' }
$plain = $null
$env:NOTIFY_EMAIL = Read-Host 'Notification email'
npm install
if ($LASTEXITCODE) { throw 'npm failed' }
python -m pip install -r requirements.txt --target layer/python --platform manylinux2014_x86_64 --implementation cp --python-version 3.12 --only-binary=:all: --upgrade
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
npx serverless deploy --stage $Stage --region $Region
if ($LASTEXITCODE) { throw 'Deployment failed' }
