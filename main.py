#!/usr/bin/env python3
import requests
import os
from tabulate import tabulate
from datetime import datetime
from pprint import pprint
import aiohttp
import asyncio
import operator

async_data = []

async def make_github_async_api_request(query_string,
                                        repo_data,
                                        server='https://github.office.opendns.com/api/v3'):
    url = server+query_string
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, headers={'Authorization':'token {}'.format(os.getenv('SECRET_GITHUB_TOKEN'))}) as response:
                #print (f'requested {url}')
                json = await response.json()
                #print(f'requested {url} rules {json}')
                bp_rules = json['protection']
                #print(bp_rules)
                #print(repo_data)
                async_data.append({
                    'Org' : repo_data['owner']['login'],
                    'Repo': repo_data['name'],
                    'Archived': repo_data['archived'],
                    'Default Branch': repo_data['default_branch'],
                    'Protection Enabled': bp_rules['enabled'],
                    'Enforcement Level': bp_rules['required_status_checks']['enforcement_level'],
                    'Contexts': bp_rules['required_status_checks']['contexts']

                })
                #print('done')
        except KeyError as ke:
            print ("E-X-C-E-P-T-I-O-N! - "+str(ke))
            print(url)
            print (json)
            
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
            
            print(f"\tProcessing branch protection for {branch_query}..." , end="\n")

            branches.append((branch_query, repo))
            
            # try:
            #     branch_data = make_github_api_request(branch_query)
            #     bp_rules = branch_data['protection']
            #
            #     #pprint(branch_data)
            #     #pprint(bp_rules)
            #
            #     if bp_rules['enabled']:
            #
            #         if bp_rules['required_status_checks']['contexts'] == [] or \
            #             bp_rules['required_status_checks']['enforcement_level'] == 'off':
            #             result = 'ENABLED but NOT CONFIGURED - TAKE ACTION'
            #         else:
            #             result = f"ENABLED - ENFORCING {bp_rules['required_status_checks']['contexts']} for {bp_rules['required_status_checks']['enforcement_level']}"
            #
            #
            #     else:
            #         result = 'NOT ENABLED - TAKE ACTION'
            # except requests.HTTPError:
            #     result = 'UNKNOWN - TAKE ACTION'
            
            
            
            # elapsed_time = datetime.now() - starttime
            # print("{} in {:.2f} secs".format(result, elapsed_time.total_seconds()))
            #
            # branches.append({
            #     'Org' : org,
            #     'Repo': repo_name,
            #     'Archived': repo['archived'],
            #     'Default Branch': branch,
            #     'Protection Enabled': bp_rules['enabled'],
            #     'Enforcement Level': bp_rules['required_status_checks']['enforcement_level'],
            #     'Contexts': bp_rules['required_status_checks']['contexts']
            #
            # })
        
    event_loop = asyncio.get_event_loop()
    for branch in branches:
        #print (branch)
        event_loop.create_task(make_github_async_api_request(*branch))
    tasks = asyncio.all_tasks(loop=event_loop)
    tasks_group = asyncio.gather(*tasks)
    event_loop.run_until_complete(tasks_group)
    async_data = sorted(async_data, key=operator.itemgetter('Repo'))
    async_data = sorted(async_data, key=operator.itemgetter('Org'))
    print(tabulate(async_data, headers='keys', showindex='always'))
