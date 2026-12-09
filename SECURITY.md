# Security Policy

## Supported Versions

The `main` branch is used for this CIS GitHub Benchmark lab.

## Reporting a Vulnerability

Please report suspected security vulnerabilities privately to the repository owner.

Do not publish passwords, access tokens, or sensitive information in public issues.

## Historical Gitleaks findings

The configuration reads credentials from environment variables. The historical
findings in commit fc400ea7aaa69a3386cc9c45429492e45dedf915 were reviewed without
using either value to authenticate.

| File and line in that commit | Rule | Disposition |
| --- | --- | --- |
| database_config.py:6 | aws-access-token | The literal exactly matches the access key ID example in the AWS IAM documentation. |
| database_config.py:7 | github-pat, generic-api-key | Both rules matched one assignment. The literal exceeds the classic PAT format, and the substring matched by Gitleaks fails the documented offline checksum. No application code in the current tree consumes this value. |

The three entries in [.gitleaksignore](.gitleaksignore) identify the exact commit,
file, rule and line. The Gitleaks job continues to scan Git history and fails on
other findings. Keep credential values out of finding summaries.

[AWS access key examples](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html) ·
[GitHub token checksum](https://github.blog/engineering/platform-security/behind-githubs-new-authentication-token-formats/)
