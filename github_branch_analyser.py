#!/usr/bin/env python3
import requests
import click
import os
from tabulate import tabulate
import operator


SECRET_GITHUB_TOKEN = os.getenv('SECRET_GITHUB_TOKEN')

def make_github_api_request(query_string,
                            server='https://github.office.opendns.com/api/v3'):
    url = server+query_string
    req = requests.get(url,  headers={'Authorization':'token {}'.format(SECRET_GITHUB_TOKEN)})
    req.raise_for_status()
    return req.json()

def make_paginated_github_api_requst(query_string, rate=100):
    page, returned = 1, rate
    all_data = []
    while returned >= rate:
        paginated_string = '{}&page={}&per_page={}'.format(query_string, page, rate)
        data = make_github_api_request(paginated_string)
        returned = len(data)
        page = page + 1
        for x in data:
            all_data.append(x)
    return all_data



@click.command()
@click.option('--organization', '-o', multiple=True, default=["Quadra"], help="One or multiple organizations to report on")
def github_branch_analyser(organization):
    """This script analyses repos in the supplied organization(s) and reports on each repos branch proections."""
    branches = []
    for org in organization:
        print("Proecessing repos for {}".format(org))
        repos_raw = make_paginated_github_api_requst("/orgs/{}/repos?".format(org))
        for repo in repos_raw:
            repo_name = repo['name']
            branch = repo['default_branch']
            branch_query = f'/repos/{org}/{repo_name}/branches/{branch}'
            
            print(f"\tProcessing branch protection for {branch_query}..." , end="")

            try:
                branch_data = make_github_api_request(branch_query)
                bp_rules = branch_data['protection']
                bp_detail = make_github_api_request(f'{branch_query}/protection')

                # Yuck, patch potential missing data
                if 'required_pull_request_reviews' not in bp_detail:
                    bp_detail['required_pull_request_reviews'] = {
                                'dismiss_stale_reviews' : False,
                                'require_code_owner_reviews': False,
                                'required_approving_review_count': 0
                                }
                print("Done")
            except requests.HTTPError as http_error:
                # Yuck, patch potential missing data
                bp_detail = {'required_pull_request_reviews' : {
                                'dismiss_stale_reviews' : False,
                                'require_code_owner_reviews': False,
                                'required_approving_review_count': 0
                                }
                            }
                print(f"ERROR! ({http_error})")

            branches.append({
                'Org' : org,
                'Repo': repo_name,
                'Archived': repo['archived'],
                'Default Branch': branch,
                'Protection Enabled': bp_rules['enabled'],
                'Enforcement Level': bp_rules['required_status_checks']['enforcement_level'],
                '# Required Reviewer': bp_detail['required_pull_request_reviews']['required_approving_review_count'],
                'Dismiss Stale Review': bp_detail['required_pull_request_reviews']['dismiss_stale_reviews'],
                'Code Owner Review': bp_detail['required_pull_request_reviews']['require_code_owner_reviews'],
                'Contexts': bp_rules['required_status_checks']['contexts']
            
            })

    # double sort for alphanumeric
    branches = sorted(branches, key=operator.itemgetter('Repo'))
    branches = sorted(branches, key=operator.itemgetter('Org'))
    print(tabulate(branches, headers='keys', showindex='always'))

if __name__ == '__main__':
    github_branch_analyser()