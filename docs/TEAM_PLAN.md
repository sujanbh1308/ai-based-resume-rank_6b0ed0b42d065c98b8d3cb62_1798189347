# Team Plan

## 1. Team

| Member | Role |
|---|---|
| Sujan Basavaraj Huded | Team Leader; backend deployment and integration |
| Aman M C | Authentication and upload |
| Veeresh S M | Resume analysis and chatbot |
| Syed Sanaullah | Frontend and documentation |

## 2. Responsibilities

| Member | Main responsibilities |
|---|---|
| Sujan Basavaraj Huded | Deployed the backend with AWS SAM; tuned Lambda memory; hosted the frontend on AWS Amplify; set up and managed the GitHub repository; ran the integration, performance and acceptance tests |
| Aman M C | Registration and login with bcrypt and JWT; the pre-signed S3 upload flow and file validation |
| Veeresh S M | Resume parsing, skill extraction, candidate scoring, job matching and the chatbot |
| Syed Sanaullah | React dashboard, ranking and comparison screens; architecture, testing and final reports |

All members took part in design reviews, testing and the final demonstration.

## 3. Task allocation by milestone

| Task | Owner | Support |
|---|---|---|
| 1.1 Define the problem and requirements | Syed Sanaullah | All members |
| 1.2 Design the cloud architecture | Sujan Basavaraj Huded | Veeresh S M |
| 2.1 Set up AWS and development tools | Sujan Basavaraj Huded | All members |
| 2.2 Create the project structure and configuration | Sujan Basavaraj Huded | Syed Sanaullah |
| 3.1 Build user authentication | Aman M C | Sujan Basavaraj Huded |
| 3.2 Build resume upload and parsing | Aman M C | Veeresh S M |
| 4.1 Build resume analysis and history | Veeresh S M | Aman M C |
| 4.2 Build the chatbot and dashboard | Veeresh S M | Syed Sanaullah |
| 5.1 Integrate and optimise the system | Sujan Basavaraj Huded | All members |
| 5.2 Secure the platform and handle errors | Sujan Basavaraj Huded | Aman M C |
| 6.1 Test the platform | Syed Sanaullah | All members |
| 6.2 Deploy with AWS SAM | Sujan Basavaraj Huded | Syed Sanaullah |

## 4. Working method

- **Source control:** one private GitHub repository; changes are committed with short descriptive messages
- **Environments:** the backend runs on AWS (stack `resume-ai`); each member can run the frontend locally with `npm run dev`
- **Testing:** automated tests are run before every deployment (`python -m pytest tests`)
- **Secrets:** never committed; `.env.local`, `.jwt-secret` and key files are in `.gitignore`
- **Reviews:** the team reviews each milestone against the requirements in `docs/REQUIREMENTS.md`

## 5. Definition of done

A task is done when its code is in the repository, its tests pass, it works on the deployed site, and its result is documented with a screenshot where relevant.

## 6. Risks and how they were handled

| Risk | Handling |
|---|---|
| Unreliable internet during deployment and testing | Used a mobile hotspot and re-ran failed steps |
| Organisation policy blocking CloudFront and some Amplify commands | Hosted the frontend through the Amplify console and used hash-based routing |
| Slow login caused by bcrypt on a low-memory Lambda | Raised Lambda memory to 1024 MB |
| Accidental exposure of credentials or personal data | `.gitignore` rules, a scan of tracked files and git history, access-key rotation, and blurring personal details in screenshots |
| Resumes containing real personal data | Sample resumes used for demonstrations; real resumes kept out of the repository |
