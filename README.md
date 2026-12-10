# AI News Clustering and Classification

An end-to-end Natural Language Processing (NLP) project that automatically discovers topics in technology news articles and classifies them using Machine Learning and Deep Learning techniques.

The project combines semantic text embeddings, dimensionality reduction, unsupervised clustering, and transformer-based text classification to organize large collections of technology news.

## Project Overview

This project processes technology news articles collected from three sources:

- TechCrunch
- 9to5Mac
- 9to5Google

The pipeline includes web scraping, data cleaning, AI-based summarization, feature engineering, K-Means clustering, cluster labeling, dataset splitting, and DistilBERT classification.

## Dataset

- Original cleaned dataset: 69,891 articles
- Working dataset: 50,000 articles
- News sources: 3
- Dataset features: 17 columns
- Missing values: 0
- Empty AI summaries: 0
- Duplicate GUIDs: 0

The complete dataset is not included in this repository because of its size.

## Project Workflow

### 1. Web Scraping
Collected technology news articles from the selected news sources using Python.

Main files:
- `scrapping.py`
- `articles.csv`

### 2. Data Cleaning and AI Summarization
Cleaned the collected articles, removed unwanted records, prepared article summaries, and generated AI-based summaries.

Main files:
- `cleaning.py`
- `cleaning_report.txt`
- `articles_clean_50000.csv`
- `articles_ai_summary_50000.csv`

### 3. Feature Engineering and Text Embeddings

Used the Sentence Transformer model:

`sentence-transformers/all-MiniLM-L6-v2`

Generated semantic embeddings for 50,000 articles.

- Embedding dimensions: 384
- Embedding shape: `(50000, 384)`

Applied UMAP to reduce the embedding dimensions from 384 to 15.

- UMAP output shape: `(50000, 15)`

Main files:
- `feature_engineering.ipynb`
- `embeddings_50000.npy`
- `umap_embeddings_50000.npy`
- `embedding_progress.txt`

### 4. K-Means Clustering

Applied K-Means clustering to the complete 50,000-article dataset.

- Final number of clusters: 15
- Explored multiple K values.
- Selected K=15 for the final clustering configuration.
- Evaluated clustering using the Silhouette Score.

Silhouette Score: Approximately 0.058 (calculated on a 5,000-article sample).

### 5. Cluster Labeling

Analyzed representative articles from the generated clusters and assigned meaningful topic names.

The final 15 topic categories include:

1. Startup Events & Tech Conferences
2. Apple Ecosystem, Wearables & Smart Devices
3. Technology Industry & Company Developments
4. Apple Business, Market & Regulatory News
5. Apple Devices, Mac Apps & Ecosystem
6. Apple Software & Operating System Updates
7. Artificial Intelligence & AI Companies
8. Digital Platforms, Apps & Social Media
9. Technology Deals, Pricing & Subscriptions
10. Startup Funding, Investment & Valuations
11. Cybersecurity, Privacy & Technology Regulation
12. Smartphones & Mobile Devices
13. Google, Android & AI Products
14. Streaming, Entertainment & Gaming
15. Consumer Technology & Hardware

Main files:
- `clustering.ipynb`
- `articles_with_cluster_labels.csv`
- `cluster_names.csv`

### 6. Dataset Splitting

Divided the labeled dataset into training, validation, and testing subsets.

| Dataset | Articles | Percentage |
|---|---:|---:|
| Training | 35,000 | 70% |
| Validation | 7,500 | 15% |
| Testing | 7,500 | 15% |
| Total | 50,000 | 100% |

Stratified splitting was used to maintain cluster distribution.

Main files:
- `datasplit.ipynb`
- `train.csv`
- `validation.csv`
- `test.csv`

### 7. DistilBERT Model Training

Trained a transformer-based text classification model using:

`distilbert-base-uncased`

The model uses article titles and AI-generated summaries to predict topic categories.

Training configuration:

- Maximum sequence length: 256
- Batch size: 16
- Learning rate: 2e-5
- Weight decay: 0.01
- Training epochs: 5
- Best checkpoint: Epoch 3

Main files:
- `model training.ipynb`
- `config.json`
- `label_mapping.json`
- `model.safetensors`
- `tokenizer_config.json`
- `tokenizer.json`
- `training_history.csv`

### 8. Model Evaluation

Evaluated the best DistilBERT checkpoint on the test dataset containing 7,500 articles.

#### Final Test Results

| Metric | Score |
|---|---:|
| Accuracy | 87.31% |
| Macro Precision | 87.56% |
| Macro Recall | 87.59% |
| Macro F1-Score | 87.54% |
| Weighted Precision | 87.32% |
| Weighted Recall | 87.31% |
| Weighted F1-Score | 87.27% |

- Correct predictions: 6,548
- Incorrect predictions: 952

Evaluation files include:
- `final test evaluation.ipynb`
- `test_metrics.json`
- `classification_report.txt`
- `confusion_matrix.csv`
- `confusion_matrix.png`
- `test_predictions.csv`

**Evaluation Note:** The model was evaluated against K-Means-generated cluster labels. These metrics measure how well DistilBERT reproduces the clustering-generated labels, not agreement with independently human-verified ground truth.

### 9. Data Visualization

Created visualizations to understand the discovered clusters and analyze model performance.

The visualization notebook is:

`Data_Visualization.ipynb`

Visualizations include:

- Cluster Distribution
- UMAP Cluster Visualization
- Confusion Matrix
- Training Loss
- Training Performance

## Technologies and Tools

- Python
- Google Colab
- Jupyter Notebook
- Pandas
- NumPy
- Matplotlib
- Seaborn
- Scikit-learn
- Sentence Transformers
- UMAP
- K-Means Clustering
- PyTorch
- Hugging Face Transformers
- DistilBERT
- Git and GitHub

## Repository Structure

```text
pre-internship-final-project/
│
├── clustering/
│   ├── articles_with_cluster_labels.csv
│   ├── cluster_names.csv
│   ├── clustering.ipynb
│   └── kmeans_labels_*.npy
│
├── data split/
│   ├── datasplit.ipynb
│   ├── train.csv
│   ├── validation.csv
│   └── test.csv
│
├── Feature_Engineering/
│   ├── feature_engineering.ipynb
│   ├── embeddings_50000.npy
│   ├── umap_embeddings_50000.npy
│   └── embedding_progress.txt
│
├── final report/
│   └── Limeox_News_Pipeline_Final_Report.pdf
│
├── model evaluation/
│   ├── Data_Visualization.ipynb
│   ├── final test evaluation.ipynb
│   ├── test_metrics.json
│   ├── test_predictions.csv
│   ├── classification_report.txt
│   ├── confusion_matrix.csv
│   └── confusion_matrix.png
│
├── model training/
│   ├── model training.ipynb
│   ├── config.json
│   ├── label_mapping.json
│   ├── model.safetensors
│   ├── tokenizer_config.json
│   ├── tokenizer.json
│   └── training_history.csv
│
├── scrapping+cleaning+ai summaries/
│   ├── scrapping.py
│   ├── cleaning.py
│   ├── cleaning_report.txt
│   ├── articles.csv
│   ├── articles_clean_50000.csv
│   ├── articles_ai_summary_50000.csv
│   ├── articles_ai_summaries_test.csv
│   └── articles_ai_summaries_improved_test.csv
│
├── README.md
├── .gitignore
└── requirements.txt
```

## Future Improvements

- Improve clustering quality and topic separation.
- Evaluate topic labels using human-verified data.
- Experiment with additional embedding and clustering techniques.
- Improve classification performance.
- Develop an interactive news classification application.

## Conclusion

This project demonstrates a complete NLP pipeline for analyzing and organizing technology news articles.

By combining semantic embeddings, UMAP, K-Means clustering, and DistilBERT, the system discovers meaningful news topics and learns to classify articles into the discovered categories.