#!/bin/bash
sshpass -p raspberry ssh pi@$(./get_pi_address.py)
