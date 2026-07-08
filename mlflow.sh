#!/bin/bash

mlflow server --backend-store-uri sqlite:///mlflow.db --port 7777
