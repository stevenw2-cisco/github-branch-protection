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
                    withCredentials ([usernamePassword(credentialsId: 'github_token', passwordVariable: 'SECRET_GITHUB_TOKEN', usernameVariable: 'GITHUB_USER')]) {
                        sh """
                           python3 -m venv venv
                           . ./venv/bin/activate
                           pip3 install -r requirements.txt
                           python3 github_branch_analyser.py -o Discovery
                        """
                    }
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