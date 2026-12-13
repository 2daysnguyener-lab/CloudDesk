# CloudDesk | Serverless IT Help Desk
Justin Nguyen — Cloud Application Development 2

CloudDesk organizes IT support tickets, attachments and status notifications. Inspired by IT help desk shadowing; this is an independent educational prototype, not an official WSU Tech system.

## Architecture
```mermaid
flowchart TD
 UI[React / Postman] --> API[REST API Gateway]
 API --> L[Six Python Lambda functions]
 L --> SSM[SSM SecureString]
 L --> DB[DynamoDB tickets]
 L --> SNS[SNS email]
 L --> S3[Private S3 presigned URL]
 UI -->|PUT attachment| S3
 L --> Layer[Validation dependency layer]
```
See documentation/Architecture_Report.pdf.

## Windows setup (PowerShell)
Install Node.js 24, Python 3.12, AWS CLI v2 and Git. Configure an authorized AWS sandbox account using `aws configure` or your course's temporary credentials. Verify `aws sts get-caller-identity`. Serverless v4 may require login (`npx serverless login` after npm install) and licensing depending on your account. Use us-east-1 unless your course requires another region. From repository root run:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
```
Enter a unique random token (24+ characters) and your notification email. Confirm the SNS subscription from your inbox. Keep the token private. Copy the REST API base URL including stage from deployment output. The script installs Linux x86_64 wheels into a Lambda layer. Do not commit generated layer dependencies (`layer/` is ignored).

## React dashboard
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 (use this exact origin). Enter the deployed API URL and token; neither is persisted. If using a different origin, set FRONTEND_ORIGIN before deploying. This is a local portfolio UI, not publicly hosted.

## REST API
All requests require X-Api-Token. JSON requests require Content-Type: application/json.
| Method | Path | Body / result |
|---|---|---|
| POST | /tickets | title, description, priority (Low/Medium/High); 201 |
| GET | /tickets | array; 200 |
| GET | /tickets/{id} | ticket; 200 or 404 |
| PUT | /tickets/{id} | title, description, priority or status (Open/In progress/Resolved); 200 |
| DELETE | /tickets/{id} | deleted flag; 200 |
| POST | /tickets/{id}/attachments | filename, contentType; presigned uploadUrl and key; 200 |

Import postman/CloudDesk.postman_collection.json. Set baseUrl and apiToken locally (do not export the token). Run requests in order; create saves ticketId. For attachment upload, use the returned URL in a separate PUT with raw binary file and matching Content-Type (image/png in example). Verify object in S3. Delete ticket last. Test unauthorized access with an incorrect token (401). Notifications are best effort: notificationSent means SNS accepted the message, not email delivery.

## Security and limitations
Separate IAM roles restrict DynamoDB actions, SNS and S3 access; SSM is scoped to the single parameter. Default AWS-managed SSM encryption is used. Token is retrieved at runtime, never bundled. All endpoints share one administrator token; not production multi-user authentication. S3 blocks public access and uses encrypted storage and five-minute upload URLs. CORS is not authentication. UI file size check is not server-enforced. Attachments are not indexed or removed on ticket deletion; cleanup empties the bucket. Listing scans the table and is intended for small datasets. Do not upload real sensitive support records.

## Tests
`python -m pip install -r requirements.txt boto3 pytest` then `python -m pytest`. These tests cover validation only. Live integration tests require AWS.

## Submission evidence (capture yourself)
Save screenshots in screenshots/: deployment terminal, six Lambda functions, DynamoDB key and capacity, private S3 bucket and uploaded file, API Gateway methods, confirmed SNS email, SSM parameter name (not value), each Postman endpoint, dashboard, cleanup confirmation. Add image links here after capture. Never capture tokens or presigned URLs. No deployment evidence is included because this package has not been deployed.

## Cleanup
After screenshots, from root run `powershell -ExecutionPolicy Bypass -File scripts/cleanup.ps1`. This deletes attachment objects, removes the Serverless stack and deletes the external SSM parameter. Verify CloudFormation deletion and check CloudWatch for residual log groups; delete only this project's remaining logs. Capture evidence. AWS charges may apply; use a sandbox and budget alerts.

## GitHub
Extract the ZIP, open CloudDesk in VS Code, create an empty GitHub repository, then `git init`, `git add .`, `git commit -m "Initial CloudDesk project"`, `git branch -M main`, `git remote add origin YOUR_REPOSITORY_URL`, `git push -u origin main`. Submit the repository URL and report to Canvas.
