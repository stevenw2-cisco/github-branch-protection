pipeline {
    agent {
        label 'cdaas-agent-discovery-generic'
    }
    options {
        disableConcurrentBuilds()
        instanceType('t3.2xlarge')
        instanceExecutors('8')
        ansiColor('xterm')
    }
    stages {
        stage('Run') {
            steps {
                script {
                    sh """
                       python3 -m venv venv
                       source ./venv/bin/activate
                       pip3 install -r requirements.txt
                       python3 github_branch_protection.sh -o Discovery
                    """
                }
            }
        }
    }
    post {
        always {
            cleanWs()
        }
    }
}