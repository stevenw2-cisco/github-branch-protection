#!/usr/bin/env python3
import requests
import os
from tabulate import tabulate
from datetime import datetime
import operator

def make_github_api_request(query_string,
                            server='https://github.office.opendns.com/api/v3'):
    url = server+query_string
    #print("Requesting {}".format(url))
    req = requests.get(url,  headers={'Authorization':'token {}'.format(os.getenv('SECRET_GITHUB_TOKEN'))})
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



if __name__ == '__main__':
    branches = []
    for org in ["quadra-pypi", "quadra-ansible", "Quadra", "quadra-images", ]:
        print("Proecessing repos for {}".format(org))
        repos_raw = make_paginated_github_api_requst("/orgs/{}/repos?".format(org))
        #pprint(repos_raw)
        for repo in repos_raw:
            starttime = datetime.now()

            repo_name = repo['name']
            branch = repo['default_branch']
            branch_query = f'/repos/{org}/{repo_name}/branches/{branch}'
            
            print(f"\tProcessing branch protection for {branch_query}..." , end="")
            
            try:
                branch_data = make_github_api_request(branch_query)
                bp_rules = branch_data['protection']
                
                #pprint(branch_data)
                #pprint(bp_rules)

                if bp_rules['enabled']:
                    
                    if bp_rules['required_status_checks']['contexts'] == [] or \
                        bp_rules['required_status_checks']['enforcement_level'] == 'off':
                        result = 'ENABLED but NOT CONFIGURED - TAKE ACTION'
                    else:
                        result = f"ENABLED - ENFORCING {bp_rules['required_status_checks']['contexts']} for {bp_rules['required_status_checks']['enforcement_level']}"
                        
                    
                else:
                    result = 'NOT ENABLED - TAKE ACTION'
            except requests.HTTPError:
                result = 'UNKNOWN - TAKE ACTION'
            
            
            
            elapsed_time = datetime.now() - starttime
            print("{} in {:.2f} secs".format(result, elapsed_time.total_seconds()))
            
            branches.append({
                'Org' : org,
                'Repo': repo_name,
                'Archived': repo['archived'],
                'Default Branch': branch,
                'Protection Enabled': bp_rules['enabled'],
                'Enforcement Level': bp_rules['required_status_checks']['enforcement_level'],
                'Contexts': bp_rules['required_status_checks']['contexts']
            
            })
        
    branches = sorted(branches, key=operator.itemgetter('Repo'))
    branches = sorted(branches, key=operator.itemgetter('Org'))
    print(tabulate(branches, headers='keys', showindex='always'))
