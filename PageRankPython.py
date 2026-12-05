# %% [markdown]
# ## Markov Sim & PageRanking - Create a network with a Wikipedia crawl

# %% [markdown]
# Start by creating a function `get_link_titles` to get the all the links a wikipedia page has by using the wiki api.

# %%
import requests

# Set to None for live Wikipedia links, or use YYYY, YYYYMM, YYYYMMDD,
# or YYYYMMDDhhmmss to use Wayback captures nearest that target within its year.
wayback_timestamp = None
# wayback_timestamp = "201504"

def get_link_titles(page_title):
    if wayback_timestamp is not None:
        from WayBackMachine import get_link_titles as get_wayback_link_titles
        return get_wayback_link_titles(page_title, wayback_timestamp)

    url = "https://en.wikipedia.org/w/api.php"

    headers = {
        "User-Agent": "PageRankStudentProject/1.0 (bloj7661@colorado.edu)"
    }

    params = {
        "action": "query",
        "format": "json",
        "titles": page_title,
        "prop": "links",
        "pllimit": "max"
    }

    link_titles = []

    while True:
        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=15
        )
        response.raise_for_status()

        data = response.json()

        pages = data["query"]["pages"]

        for page in pages.values():
            page_link_titles = [
                link["title"]
                for link in page.get("links", [])
                if link["ns"] == 0
                and "(identifier)" not in link["title"]
                and "(disambiguation)" not in link["title"]
                and link["title"] != page_title
            ]

            link_titles.extend(page_link_titles)

        # Handle pagination
        if "continue" not in data:
            break

        params.update(data["continue"])

    return link_titles

# %% [markdown]
# Create a small class that makes keeping track of pages to visit, and getting a random one faster, which is used in the next part.

# %%
import numpy as np

class RandomizedSet:
    def __init__(self, rng=None):
        self.items = []
        self.item_to_index = {}
        self.rng = rng if rng is not None else np.random.default_rng()

    def __len__(self):
        return len(self.items)

    def add(self, item):
        if item not in self.item_to_index:
            self.items.append(item)
            self.item_to_index[item] = len(self.items) - 1

    def update(self, items):
        for item in items:
            self.add(item)

    def remove(self, item):
        if item in self.item_to_index:
            remove_index = self.item_to_index[item]
            last_item = self.items[-1]

            self.items[remove_index] = last_item
            self.items.pop()

            self.item_to_index[last_item] = remove_index
            self.item_to_index.pop(item)

    def get_random(self):
        if len(self.items) == 0:
            return None

        rand_index = self.rng.integers(0, len(self.items))
        return self.items[rand_index]

# %% [markdown]
# Start from a starting set of Wikipedia page names.
# 
# It then gets all the links from each Wikipedia page in `start_page_titles`, selects `max_page_link_titles` of them, and adds them to the `page_titles` set. Here, `page_titles` represents all of the pages in our graph.
# 
# Once the links from the starting pages have been added, it randomly selects another page from `page_titles` that has not been selected yet, and again gets its links and adds them to `page_titles`. This process of randomly selecting an unvisited page in `page_titles` and adding its links repeats until the number of pages in `page_titles` is greater than or equal to `max_page_titles`, or all the pages have been visited.
# 
# Once the step above finishes, it means we have selected all of the pages for our sample network. Now we need to get the links of every page in `page_titles` and store them in the `page_title_to_link_titles` dictionary, because we only got the links of a select few pages in the last step. We do this so we can build the transition matrix next.

# %%
import time

# Set the seed so that random selections are reproducible
rng = np.random.default_rng(42)
page_title_to_link_titles = {}


# I updated this so we can choose to have a maximum number of titles if max = True (Default), otherwise pull all link titles from each page if max = False. I haven't updated past this function, 
# though, so we still need to make more changes to allow pulling of all titles. 
def add_link_titles(page_title, page_titles, max_add=10, max = True):
    print("Added page:", page_title)
    
    link_titles = get_link_titles(page_title)
    page_title_to_link_titles[page_title] = link_titles

    if max == True:
        size = min(max_add, len(link_titles))
        selected_link_titles = rng.choice(link_titles, size=size, replace=False).tolist() #randomly select

    else:
        selected_link_titles = link_titles #add all links for a page

    print("Selected links:", selected_link_titles, "\n")
    
    page_titles.update(selected_link_titles)

    return selected_link_titles

page_titles = set()
pages_to_visit = RandomizedSet(rng)

start_page_titles = ["Artificial intelligence"]
# start_page_titles = ["Chess"]
# start_page_titles = ["Artificial intelligence", "Chess"]

# The ratio of max_page_titles / max_page_link_titles heavily impacts the relatedness of the final graph of websites
# I found that 5 / 1 is a good ratio to make final nodes decently relavent to each other
# That is to say I think max_page_titles = 5 * max_page_link_titles is good
# Generally, the lower the ratio, the more connected the final graph will be, and the higher the ratio the more unrelated the final graph will be
max_page_titles = 100
max_page_link_titles = 20

print("Fetching pages...\n")

# Adds the links of the starting pages
for page_title in start_page_titles:
    page_titles.add(page_title)

    link_titles = add_link_titles(page_title, page_titles, max_page_link_titles)

    pages_to_visit.update(link_titles)

# Selects a random page than hasn't been visited, gets its links, and adds them to page_titles
while len(page_titles) < max_page_titles and len(pages_to_visit) > 0:
    rand_page_title = pages_to_visit.get_random()
    pages_to_visit.remove(rand_page_title)

    page_titles.add(rand_page_title)
    max_add = min(max_page_titles - len(page_titles), max_page_link_titles)
    link_titles = add_link_titles(rand_page_title, page_titles, max_add)
    pages_to_visit.update(link_titles)

print("Finalizing links...")

# Gets links of every page and makes sure all of them are in the selected page titles
for page_title in page_titles:
    if page_title in page_title_to_link_titles:
        page_title_to_link_titles[page_title] = [link_title for link_title in page_title_to_link_titles[page_title] if link_title in page_titles]
    else:
        page_title_to_link_titles[page_title] = [link_title for link_title in get_link_titles(page_title) if link_title in page_titles]
    
    # Uncomment if getting rate limit errors
    # Can also chage sleep duration
    # time.sleep(0.25)

print("\nPage titles:", page_titles)

# %% [markdown]
# Construct the transition matrix using the `page_title_to_link_titles` dictionary set up in the last step. All the rows of the transition matrix sum to 1, and if a page has no links to the others, we replace each entry in row with $ \frac{1}{n} $.
# 
# Then modify the transition matrix by doing $ P = alpha \cdot P + \frac{(1 - alpha)}{n} I$.
# 
# This makes the matrix guarenteed to be irreducible, so that a unique stationary distribution exist and we can apply the pagerank algorithm to get the final rankings of each page.

# %%
page_titles_list = sorted(page_titles)
page_title_to_index = {}

n = len(page_titles_list)

P = np.zeros((n, n))

for i, page_title in enumerate(page_titles_list):
    page_title_to_index[page_title] = i

for row, page_title in enumerate(page_titles_list):
    link_titles = page_title_to_link_titles[page_title]

    if len(link_titles) == 0:
        P[row, :] = 1 / n
    else:
        for link_title in link_titles:
            index = page_title_to_index[link_title]
            P[row, index] = 1 / len(link_titles)   

P_raw = P.copy()
alpha = 0.85
P = alpha * P + (1 - alpha) / n

print("P Matrix:")
print(P)

# %% [markdown]
# To get the final rankings of each page mathematically, we can get the eigenvector of the modified P matrix that corresponds to the eigenvalue $ \lambda = 1 $. Since each row of P sums to 1, and it is irriducible, $ \lambda = 1 $ is garenteed to be one of the eigenvalues, with all the others less than 1.
# 
# The eigenvector that corresponds to the eigenvalue $ \lambda = 1 $ is our final rankings of each page, as it represents the distribution not changing when multiplied by the P matrix.

# %%
eigenvalues, eigenvectors = np.linalg.eig(P.T)

idx = np.argmin(np.abs(eigenvalues - 1))

pagerank = np.real(eigenvectors[:, idx])
pagerank /= pagerank.sum()

print("Final page rankings using eigenvalues of P:")
print(pagerank)

# %% [markdown]
# We can also compute the final page rankings iteratively, by multiplyung the P matix by the previous $ x $ vector in each iteration. When the change between the previous $ x $ vector and the new one falls below a certain threshhold, we have found the stationary distribution, and the final $ x $ vector is our final page rankings.
# 
# > Note that the final $ x $ vector should nearly match the eigenvector corresponding to the eigenvalue $ \lambda = 1 $ found in the previous step, given that the number of iterations is large enough.

# %%
x = np.ones(n) / n

iterations = [x.copy()]
iteration_count = 50

for _ in range(iteration_count):
    x = x @ P
    x /= x.sum()
    iterations.append(x.copy())

print(f"Final page rankings after iterating {iteration_count} times:")
print(x)

# %% [markdown]
# We can graph the ranks of each page as iterations go on to see them converging to the stationary distribution.

# %%
import matplotlib.pyplot as plt

iterations = np.array(iterations)

# Sort pages by final PageRank
sorted_indices = np.argsort(x)[::-1]
top_10_indices = sorted_indices[:10]

# Create the figure before plotting
plt.figure(figsize=(12, 6))

# Plot top 10 first, in PageRank order
for rank, i in enumerate(top_10_indices, start=1):
    plt.plot(
        range(iteration_count + 1),
        iterations[:, i],
        label=f"#{rank} {page_titles_list[i]}"
    )

# Plot remaining pages without legend labels
for i in sorted_indices[10:]:
    plt.plot(range(iteration_count + 1), iterations[:, i], label="_nolegend_")

# Move legend outside the graph
plt.legend(
    title="Top 10 Pages",
    loc="upper left",
    bbox_to_anchor=(1.02, 1)
)

plt.xlabel("Iteration")
plt.ylabel("PageRank probability")
plt.title("PageRank convergence over iterations")
plt.grid()

# Make room for the legend
plt.tight_layout()
plt.show()

# %%
print("Final Rankings:")

for i in range(n):
    nth_index = sorted_indices[i]

    print(f"#{i + 1}", page_titles_list[nth_index], ":", x[nth_index])

# %% [markdown]
# ## Analyzing Structure/Connectedness of Open Wikipedia Network

# %% [markdown]
# ### Analysis of P

# %% [markdown]
# #### Visual Analysis with Clustered Heatmap

# %% [markdown]
# We can analyze the connectedness of a network by analyzing its transition probability matrix P. We can cluster P to reveal subnetworks that maximally connect within themselves yet do not connect between eachother.
# 
# Here is what the unclustered transition probability matrix looks like:

# %% [markdown]
# Let us first visualize the connectedness of P with a heatmap of the clustered transition probability matrix P'.
# 
# Scipy's linkage function clusters a matrix by Euclidean distance between its rows. 

# %%
from scipy.cluster.hierarchy import fcluster, linkage
import numpy as np
import pandas as pd
import seaborn as sns

P_df = pd.DataFrame(P,index=page_titles_list,columns=page_titles_list) #create a dataframe so that we can see page titles in the heatmap
sns.heatmap(P_df);

# %%
cluster_structure = linkage(P_df.values,method='ward')
Pprime = sns.clustermap(P_df,row_linkage=cluster_structure,col_linkage=cluster_structure)

#target_rows = 
#row_positions = [P_df.index.get_loc(r) + 0.5 for r in target_rows]
#col_positions = [data.columns.get_loc(c) + 0.5 for c in target_cols]

#ax.set_yticks(row_positions)
#ax.set_yticklabels(target_rows, rotation=0)

#ax.set_xticks(col_positions)
#ax.set_xticklabels(target_cols, rotation=45)


# %% [markdown]
# ![](two_domain_plus_dangling_nodes_P_heatmap.png)

# %% [markdown]
# The above network actually split into three discrete domains upon clustering. The top and bottom domains are two large subnetworks: the top domain includes topics such as artificial intelligence, corporations, and universities. The bottom domain includes topics in the arts and sciences. They are separated by a set of nearly completely black rows; these are 'dangling nodes', ie websites with no outlinks to other pages in the network. This example shows how clustering the P matrix can reveal topic groups, which are subnetworks of webpages that share similar contents. Also of note is that the bottom left corner of the heatmap has higher transition probabilities than the top right; this indicates that the bottom domain links to the top domain more so than the top domain does to the bottom domain. 

# %% [markdown]
# Above are two ways of clustering a tranisition probability matrix P, based on its rows (group pages with links outgoing to similar pages, first figure) and columns (group pages with links incoming from similar pages, second figure). 
# 
# The clustered matrix P' is not symmetric because P is not symmetric: the i,j entry is the probability of a transition directly from page i to page j. Reading across a row tells what pages the row links out to, and reading up and down a column tells what pages link to the column. 
# 
# As can be seen above, the clustered P matrices has some small blocks very close to the diagonal, which are subnetworks with strong intraconnections yet weak connections with the rest of the network. P' can also have large blocks with randomly dispersed links far from diagonal, which represent a large, well connected set of webpages. 
# 
# Rows with only a couple of nonzero entries are websites that have few links to any other pages in the network. Columns with only a couple nonzero entries are webpages that are linked to by only a few pages in the network.
# 
# Also of note is that the P matrix is generally very sparse. It is unlikely that the majority of pages in a network will link to the majority of other pages in the network. This matches the prediction from Langville & Meyer that a full internet P matrix will be very sparse. 

# %% [markdown]
# A heatmap of the unadjusted matrix (above) looks quite similar to the adjusted P matrix for this network. 

# %% [markdown]
# We next identify the members of these subnetworks. Looking back at the P' matrix, we can count the number N of diagonal blocks and cut the linkage into N groups of webpages

# %%
Nblocks = 25
cluster_structure = linkage(Praw_df.values,method='ward')
trimmed_cluster_structure = fcluster(cluster_structure,t=Nblocks,criterion='maxclust') #cut the structure into at most Nblocks groups
clustered_page_titles = pd.Series(trimmed_cluster_structure,index=P_df.index)
for group,pages in clustered_page_titles.groupby(clustered_page_titles):
    print(group,list(pages.index))

# %% [markdown]
# Remember that the groups are clustered based on hyperlink structure. A rational question is, do the webpages in a group also share similar content? That is, how well does the hyperlink structure of a network reflect the content of the webpages in that network? An overview of the pages in each block supports the idea that their contents are related. 
# 
# Nevertheless, the groups output by the clustering do not seem to match very well to the diagonal blocks that can be seen in the clustered heatmap. To recover the members of the diagonal blocks, it may be more effective to visually identify the indices of blocks and pull the corresponding entries from the page title list. 

# %% [markdown]
# #### Eigenvalue Analysis of P (Subdominant Eigenvalue = Rate of Convergence, how close second best ranking is to the first best)

# %% [markdown]
# When finding the PageRank vector, we calculated 'eigenvalues, eigenvectors = np.linalg.eig(P.T)'. 

# %%
P_eigenvalues_norm = np.abs(eigenvalues)
P_eigenvalues_norm_sorted = np.sort(P_eigenvalues_norm)
P_eigenvalues_norm_sorted

# %%
raw_eigenvalues, raw_eigenvectors = np.linalg.eig(P_raw.T)
P_raw_eigenvalues_norm = np.abs(raw_eigenvalues)
P_raw_eigenvalues_norm_sorted = np.sort(P_raw_eigenvalues_norm)

# %%
P_raw_eigenvalues_norm_sorted

# %% [markdown]
# Langville & Meyer claim that the structure of the internet almost guarantees that the first two eigenvalues of the raw transition probability matrix will both approximately equal 1. The second eigenvalue of the adjusted probability matrix should be alpha, which in this case is 0.85. Interestingly, this is not always the case with our 100-page networks. The second eigenvalue sometimes approximates 1 (unadjusted) and 0.85 (adjusted), with less than 10^-8 error (Artificial Intelligence, 11/29/2026). However, the same network at a later time has far different values that do not match prediction well: subdominant eigenvalue 0.884 (unadjusted), 0.752 (adjusted) for Artificial Intelligence, 11/30/2026, random seed 42. The network with unexpectedly low subdominant eigenvalue has far more off-diagonal connections than the network with expected subdominant eigenvalues (see figure below, compare to above graph, clustered by rows). Might our subdominant eigenvalue approach the expected value as we increase the size of our network? 
# 
# The network Artificial Intelligence, 12/2/26 PM, has unadjusted/adjusted subdominant eigenvalues 0.982/0.835, much closer to the expected 1 and 0.85. 
# 
# Clearly, the subdominant eigenvalue can change by a large amount with relatively small changes to the network. By visual analysis, many of the titles have stayed the same in the various versions of the Artificial Intelligence network, yet the adjusted subdominant eigenvalue has ranged from about 0.65 - 0.85, for alpha = 0.85. 

# %% [markdown]
# ![](smallsubdominanteigenvalue_two_domain_plus_dangling_nodes_P_heatmap.png)

# %% [markdown]
# #### $P^k$: Distance between Webpages in Network 

# %% [markdown]
# The elements of the transition probability matrix raised to the kth power, $P^k$, are the probability of transition between two webpages in k steps. If there is a k such that $P^k$ has no zero values, then the network P is **connected**, meaning that any webpage can be reached from any other webpage by following links (Olver & Shakiban 2018, Section 9.3). If a network is not connected, then it is made of at least two connected **components**, which are disconnected subnetworks that it can be reduced to. Of course, the adjusted P matrix will always be connected, because the perturbation matrix adds a small nonzero value to every entry of P. 
# 
# We next determine whether a network P is connected, which is, whether P is irreducible, by raising P to the k'th power until P has no zero entries, if possible. 

# %%
number_dangling_nodes = 0
dangling_node_indices = []
for i,row in enumerate(P_raw):
    n = len(P_raw)
    if np.all(row==1/n):
        number_dangling_nodes += 1
        dangling_node_indices.append(i)
        print(f"{page_titles_list[i]} is a dangling node.")

non_dangling_page_titles_dict = {i[0]:i[1] for i in enumerate(page_titles_list) if i[0] not in dangling_node_indices}

print(f"This network has {number_dangling_nodes} dangling nodes. {number_dangling_nodes/n * 100}% of pages in this network are dangling nodes.")

# %% [markdown]
# A significant portion of the pages in this network are dangling nodes. For the search Artificial Intelligence, 11/30/2026, random seed 42, 22% of the 100 pages are dangling nodes that do not link to any other pages in the network. This guarantees that our network is reducible, because dangling nodes are a dead end that cannot connect forward to other pages. Interestingly, this is quite similar to the expected result for the internet at large: 25% of the websites on the internet are dangling nodes (Langville & Meyer, 2005). So, the number of dangling nodes in our small Wikipedia networks may well approximate the number of dangling nodes in the internet. 
# 
# In order to look at distances between the non-dangling pages in the network, we remove the rows and columns corresponding to dangling nodes to create 'P_nd' (that is, 'P_non_dangling'), which is the square transition probability matrix consisting of only non-dangling pages. 

# %%
#remove dangling node rows and columns
P_nd = np.delete(P_raw,dangling_node_indices,axis=0)
P_nd = np.delete(P_nd,dangling_node_indices,axis=1) 
P_nd.shape

# %% [markdown]
# Now, we raise P_nd to the k'th power to look at how many steps it takes to get between websites, and if the network without the dangling nodes is reducible. 

# %%
Pk = P_nd.copy()

for k in np.arange(1,101):
    Pk = np.linalg.matrix_power(P_nd,k)
    if np.any(Pk == 0):
        if k == 100:
            print("P is reducible or takes at least 100 steps to move between websites.")
        else:
            continue
    else:
        print(f"P is irreducible. The largest distance between pages is {k} steps.")
        k = k
        break

# %%
Pk

# %% [markdown]
# We can use a heatmap to visualize the connection of the network at each degree of separation (figure below). 

# %%
#make heatmaps showing progression of connections in network as you multiply P by itself
mats_dict = {}

if k <= 10:
    for i in np.arange(1,k+1):
        mats_dict[f'{i}'] = np.linalg.matrix_power(P_nd,i)
else:
    mats_dict[1] = P_nd.copy()
    for i in np.arange(int(k/10),k+1,int(k/10)):
        mats_dict[f'{i}'] = np.linalg.matrix_power(P_nd,i)
        

# %%
fig, axes = plt.subplots(1,len(mats_dict.keys()),figsize= (4*len(mats_dict.keys()),4))

#color_min = min(m.min() for m in mats_dict.values())
#color_max = max(m.max() for m in mats_dict.values())

for (k,ax,mat) in zip(mats_dict.keys(),axes,mats_dict.values()):
    sns.heatmap(mat,ax=ax)
    ax.set_title(rf'$P^{{{k}}}$')

#plt.savefig("Pk_iterations_artificial_intelligence_12_2_26_reducible.png",dpi=300)

# %% [markdown]
# A clustered heatmap more clearly reveals the structure that emerges. For Artificial Intelligence, 12/1/2026, random seed 42, 100 pages, (figure below) the disparate links in the network quickly organize into blocks. By $P^7$, there appear to be three diagonal blocks of pages (one medium in the top left, one large in the middle, one small in the bottom right). There are also a few columns that are highly linked from top to bottom, which are pages that are linked to by amost all other pages. Notice that the colorbar for $P^7$ is the only one that doesn't go all the way down to zero, because $P^7$ is the first matrix in which every webpage is connected. 

# %% [markdown]
# ![](Pk_iterations_clustered_artificial_intelligence_12_1_26.png)

# %% [markdown]
# However, for the reducible Artificial Intelligence 12/2/26, the clustered heatmap at high iterations results in all of the transition probabilities being concentrated in a couple of pages (figure below). Over many steps, the probability of ending up in one of these high-inlink pages gets very large, and the probability of being in any other page approaches zero. The high-inlink pages must only have outlinks to eachother, so any link that reaches these pages can never leave. This is a classic pitfall of a reducible system, which prevents convergence of the PageRank algorithm: the internet user gets stuck in a subnetwork of self-linking pages and never again visits other pages. This example makes it clear that by iterating $P^k$ we are effectively performing the PageRank algorithm to gather our final rankings. It is necessary for a network to be irreducible because, otherwise, the final rankings of all but a select subnetwork of pages will be zero. 
# 
# We might predict that the PageRank vector does not converge in a reducible system, so the rate of convergence should be very slow, so the unadjusted/adjusted subdominant eigenvalue should be very close to 1/0.85. Indeed, this is what we have found: in all of the AI networks that were irreducible, the subdominant eigenvalue was smaller than expected, ranging between 0.80 - 0.93 (unadjusted) and 0.65 - 0.79 (adjusted), whereas this reducible network has larger unadjusted/adjusted subdominant eigenvalue 0.982/0.835. 
# 
# Thus, the ratio 1/$lambda_2$ approaches 1 for a reducible network. When Langville & Meyer claim that the structure of the internet usually results in $lambda_2 \approx 1$, they mean that the internet is usually reducible or so sparse as to be nearly reducible (Nearly Completely Decomposable). **<--- We could flesh this out more in the model network if you all don't think this is justified; test the claim: the more disconnected (reducible) a network is, the closer lambda_2 is to 1; and perhaps, for a very large and sparse NCD network, lambda_2 also approaches 1, even if it is still technically irreducible.**

# %% [markdown]
# ![](Pk_iterations_clustered_artificial_intelligence_12_2_26_reducible.png)

# %%
from scipy.cluster.hierarchy import leaves_list
fig, axes = plt.subplots(1,len(mats_dict.keys()),figsize= (4*len(mats_dict.keys()),4))

for (k,ax,mat) in zip(mats_dict.keys(),axes,mats_dict.values()):
    cluster_order = leaves_list(linkage(mat,method='ward'))
    ordered_mat = mat[np.ix_(cluster_order,cluster_order)]
    sns.heatmap(ordered_mat,ax=ax)
    ax.set_title(rf'$P^{{{k}}}$')

#plt.savefig("Pk_iterations_clustered_artificial_intelligence_12_2_26_reducible.png",dpi=300)


# %% [markdown]
# Some information about the graph structure is not readily available from analysis of the transition probability matrix. Instead, the **incidence matrix, I** of a graph is more amenable to some analyses. The incidence matrix is defined as follows: Every row of I is a link, and every column is a page. Each row has only two entries: +1 for the page that the link starts at, and -1 for the page that the link ends at. 
# 
# Singular value analysis of the incidence matrix allows quantification of how many webpages in a network are connected, and how close they are to being disconnected. The Gram matrix **$K=I^TI$** is known as the **Graph Laplacian**. The dimension of the kernel of I or K is the number of components in the network, so we can use dim(ker(K)) to quantify the number of subnetworks (components) in the network. The condition number of I is the ratio of the first and last singular values of I. The smaller the condition number of I, the closer two webpages in the network are to being disconnected (Olver & Shakiban 2018, Section 8.7). For this reason, we can use the condition number of the Graph Laplacian as a measure of how close a network is to being disconnected. 
# 
# First, we construct the incidence matrix for our network. We make this from 'P_nd' so that we can get an accurate understanding of the network with dangling nodes removed. We see that **I** has 917 rows and 77 columns, meaning there are 917 total links between 77 pages in the adjusted network. 

# %%
I = []
for i,row in enumerate(P_nd):
    for j,entry in enumerate(row):
        if entry != 0:
            Irow = np.zeros(len(P_nd))
            Irow[i] = 1
            Irow[j] = -1
            I.append(Irow)

I=np.array(I)
I

# %%
sns.heatmap(I);

# %% [markdown]
# The link destinations (black spots) seem evenly distributed, rather than being clustered. There are clearly columns with more black dots, indicating pages that have more inlinks. 
# 
# We next create the Graph Laplacian and find its eigenvalues, the positive square roots of which are the singular values of I.

# %%
K = I.T @ I

K_eigenvalues, K_eigenvectors = np.linalg.eig(K)

# %%
np.sort(K_eigenvalues)

# %%
I_singular_values = np.sqrt(np.sort(K_eigenvalues))
I_singular_values

# %% [markdown]
# For the irreducible AI network, we have one zero singular value (10^-15 eigenvalue of K), meaning that the dimension of the kernel of I is one. This means that the dangling-node-free network consists of one connected component, which would mean every page could be reached from every other page. Indeed, this agrees with the conclusion from $P^k$, that every non-dangling webpage is ultimately connected by less than or equal to 7 links. **<-- It would be great to find a network that is disconnected even after we remove dangling nodes!**
# 
# However, for the 'reducible' AI network, we again have only one zero singular value, which indicates that our network consists of one component. **This seems to contradict the claim that our network is reducible, because a reducible network is one that can be broken into multiple disconnected subcomponents.**

# %% [markdown]
# We can measure how close the network is to being disconnected by using its condition number. The smallest singular value is zero, so we compare the dominant singular value (8.000) to the smallest nonzero singular value, which in this case is 0.737. The condition number of this network is ~10. This is a fairly well connected network. **<-- Compare to model network with 100 pages, 2x groups, connected by less and less links, what is the condition number?**

# %%
condition_number = I_singular_values[len(I_singular_values)-1]/I_singular_values[1]
condition_number

# %% [markdown]
# For the network that we know is reducible, AI 12/2/26, there is again one zero singular value of the non-dangling network's incidence matrix. The second smallest singular value is 0.873, and the dominant singular value is 6.52, so the condition number of this network is 7.47. Interestingly, the condition number of our reducible network is smaller than the condition number of our irreducbile network, indicating that our reducible network is better connected than our irreducible one. Perhaps this is biased by the fact that only a few pages collect all of the links in our reducible network, so they appear to be more well connected?
# 
# **Why is there only one zero singular value, indicating one component, if my P^k code says the network is disconnected/reducible? Am I misinterpreting what P^k means? Or can it only be applied if P is irreducible?**
# 
# **Why is the condition number lower, indicating better connectedness, for the 'reducible' network?**

# %% [markdown]
# What we have heretofore called a 'group' is commonly known as a **strongly connected component**, a set of nodes for which any node in the set can be reached from any other node in the set via directed links. More generally, a **weakly connected component** is a set for which any node in the set can be reached from any other node via undirected links, ie ignoring whether a link is an inlink or an outlink and instead treating it as bidirectional. 
# 
# Broder et al found that, for the internet at large in 2000, approximately a quarter of the internet forms a large strong component. Over 90% forms a weak component, which leaves about 8% of pages disconnected, meaning they cannot be reached from the large strong component nor do they link to the strong component. 
#     The **(average) diameter** of a component can be measured as the average number of links between pairs of pages in the set. The diameter gives a perspective on how strongly intraconnected a component is, with a smaller diameter indicating more abundant connections between members of the component. Broder et al found a directed diameter of 28 for the largest strong component of the internet. 
#     Moving from the diameter of a component to the diameter of the entire network, there are two important numbers to quantify the connectendess of a network. The first is the % of disconnected webpages, which is the % of webpage pairs i,j for which no path exists between pages i and j. This was found to be about 75% by Broder et al- a surprisingly large fraction of webpages were found to be disconnected from eachother! The second relevant quantity is the average diameter of the entire network, which is again the average number of links to get from a random starting page to a random ending page. This was found to be 16 for directed links and 7 for undirected links in the internet at large. 
# 
# We can compare the sizes and connectedness of our networks and components generated from Wikipedia in 2026 to those of the internet at large in 2000. Of interest are the size of strongly and weakly connected components, percent disconnected pages, and diameters of our components and networks. 

# %% [markdown]
# ## Distance between pages in Artifcial Intelligence network

# %% [markdown]
# The purpose of this section is to define the main topic groups that our starting topic is associated with, and quantify how connected the starting group is to each of these other topic groups. 
# 
# Start with a network P created by a Markov sim crawl that begins in the starting topic. 
# 
# Then, use the website with topic similes to define what topic each page in the network belongs to. Choose a few of the most highly represented topics and define a few topic groups in the network consisting of the pages that belong to each topic. 
# 
# Then, quantify how connected the starting page/starting topic group is to each of the other topic groups. We can use the values of $P^k$ to get a measurement for the distance between the starting group/page and each other group. 
# 
# The entries of P^k are the probabilties of getting from one page to another in k steps (Olver & Shakiban 2018). We can look at the distance between all pages in our network by finding the minimum k for which each element of P^k becomes nonzero. 
# 
# The average distance from Group i to Group j is the average k for which P^k_i,j != 0, averaged over all pairs of websites i,j in Groups i and j. 

# %%
def get_distances(matrix, starting_group_page_titles_dict, topic_groups_dict,old_to_new_idx,K=100,convert_indices=True):
    
    if convert_indices:
        start_indices = [old_to_new_idx[int(idx)] for idx in starting_group_page_titles_dict.keys()]
    else:
        start_indices = [int(idx) for idx in starting_group_page_titles_dict.keys()]
    
    #for each topic group, start of with an  nxm matrix of 100's. n is # of starting group pages, m is # of topic group pages. 100 will represent pages separated by at least 100 links.
    distance_dict = {
        group: np.full((len(start_indices), len(page_dict)), K, dtype=int)
        for group, page_dict in topic_groups_dict.items()
    }

    P_k = matrix.copy()
    
    for k in range(1, K):
        if k > 1:
            P_k = P_k @ matrix
            
        for group, page_dict in topic_groups_dict.items():
        
            #create nxm submatrix of matrix for connections between starting and topic group. 
            if convert_indices:
                target_indices = [old_to_new_idx[int(idx)] for idx in page_dict.keys()]
            else:
                target_indices = [int(idx) for idx in page_dict.keys()]

            group_submatrix = P_k[np.ix_(start_indices, target_indices)]
            
            # Find all (i, j) pairs that are newly connected at step k. only update k the first time. we want minimum k for which pages are connected 
            newly_connected = (group_submatrix != 0) & (distance_dict[group] == K)
            distance_dict[group][newly_connected] = k

    
    avg_dist_dict = {}
    disconnections_dict = {}
    for group, dist_mat in distance_dict.items():

        # Count total pairs that remained at K, these are disconnected or separated by at least K links
        disconnections = np.sum(dist_mat == K)
        disconnections_dict[group] = disconnections

        #calculate the average distance from starting group to topic group
        connected_distances = dist_mat[dist_mat < K]
        avg_dist = np.mean(connected_distances) if len(connected_distances) > 0 else np.nan

        avg_dist_dict[group] = [avg_dist]
    
    return distance_dict, avg_dist_dict, disconnections_dict

# %% [markdown]
# To start off, we can run this on an entire matrix, to get the distance between every page and every other page. Then, use a heatmap to visualize the distance between all pairs of pages.

# %%
nd_page_titles_group_dict = {'Group':non_dangling_page_titles_dict}

# Map original page indices -> new 0..77 positions in P_nd
old_to_new_idx = {
    int(old_idx): new_idx 
    for new_idx, old_idx in enumerate(non_dangling_page_titles_dict.keys())
}

# %%
dist_mat_dict, avg_dist_dict, disconnections_dict = get_distances(P_nd,non_dangling_page_titles_dict,nd_page_titles_group_dict,old_to_new_idx,K=100)

# %%
#average distance between all connected pages in network
for dist in avg_dist_dict.items():
    print(dist)

# %%
#percent of pages that are disconnected
(list(disconnections_dict.values())[0]/P_nd.shape[0]**2)*100

# %%
dist_mat = list(dist_mat_dict.values())[0]
sns.heatmap(dist_mat); 
#plt.savefig('dist_mat_AI_12_2_2026_reducible.png',dpi=300)

# %% [markdown]
# ![](dist_mat_AI_12_2_2026_reducible.png)

# %% [markdown]
# Interesting! In AI 12/2/26, which is reducible, 7.5% of pages are disconnected, meaning 92.5% of pages are connected. Even if we raise k max to 1000, the same pages are still disconnected, so we assume these cannot be connected by any number of links. Our small wikipedia network is far more connected than Broder et al's multi-million page internet crawl, which had about 75% of its pages disconnected (Broder et al 2000). Furthermore, the heatmap has white rows at 100. This indicates that the disconnections all belong to a handful of pages that cannot link out to most other pages. These are pages with very few outlinks. **<-- See if the white rows are the same as the high-inlink columns in the P^100 matrix**
# 
# Surprisingly, most pages eventually connect to most other pages in the network. The average distance between connected webpages in our network is 3 (AI 12/2/26); this is known as the diameter of the network. Broder et al found a diamter of 28 for their meganetwork (ibid.)  It makes sense that the diameter would be larger for a much larger network. However, it is notable that the average distance does not scale linearly with the number of pages in the network, but grows at a sub-linear rate. 

# %% [markdown]
# We can get a better visualization of distances by setting K to a small value, ie K = 10, and clustering the matrix (figure below). Darker entries represent pages that are closer together (separated by fewer links). We  can clearly see on-diagonal dark boxes, which are sub-groups connected by relatively few links. 

# %% [markdown]
# ![](clust_small_dist_mat_AI_12_2_2026_reducible.png)

# %%
small_dist_mat_dict,_,_ = get_distances(P_nd,non_dangling_page_titles_dict,nd_page_titles_group_dict,old_to_new_idx,K=10)

# %%
small_dist_mat = list(small_dist_mat_dict.values())[0]
cluster_structure = linkage(small_dist_mat,method='ward')
clust_small_dist_mat = sns.clustermap(small_dist_mat,row_linkage=cluster_structure,col_linkage=cluster_structure)
#plt.savefig('clust_small_dist_mat_AI_12_2_2026_reducible.png',dpi=300)

# %% [markdown]
# Finally, we can use a Wikipedia search to create topic groups consisting of pages associated with a given topic, and see what topics Artificial Intelligence is connected with, as well as how strong those connections are based on the average distance from artificial intelligence to each group. Let the topics be the top 10 ranking pages in the PageRank analysis of our network. Let the topic group be the 500 most relevant pages on a Wikipedia search of the topic. 

# %%
top10_pages = [page_titles_list[i] for i in sorted_indices[:10]]

# %%
# adapt our internet crawl link gathering code to get first 500 pages from topic search on Wikipedia. Thanks to CoPilot for this code block. 

API_URL = "https://en.wikipedia.org/w/api.php"

HEADERS = {
    "User-Agent": "PageRankStudentProject/1.0 (bloj7661@colorado.edu)"
}

def get_search_results(query, limit=500):

    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 0,
        "gsrlimit": min(limit, 500)
    }

    response = requests.get(
        API_URL,
        params=params,
        headers=HEADERS,
        timeout=15
    )
    response.raise_for_status()

    data = response.json()

    return [
        page["title"]
        for page in data.get("query", {}).get("pages", {}).values()
    ]

# %%
source_topic_groups_dict = {} # this holds all pages associated with each topic

for topic in top10_pages: # this code takes a long time, thankfully we only have to call it once.
    print(f"Searching: {topic}")

    page_group = set(get_search_results(topic, limit=1000))

    source_topic_groups_dict[topic] = page_group

# %%
AI_page_titles = set(get_search_results("Artificial intelligence"))

# %%
AI_group_dict = {}

# %%
# now, see if any of our pages belong to these topic groups

topic_groups_dict = {} # this holds pages in our network associated with each topic

for index,page in non_dangling_page_titles_dict.items():
    for topic,source_topic_group in source_topic_groups_dict.items():
        if page in source_topic_group:
            if topic in topic_groups_dict.keys():
                topic_groups_dict[topic][index] = page
            else:
                topic_groups_dict[topic] = {}
                topic_groups_dict[topic][index] = page
    # also see if it belongs to AI group
    if page in AI_page_titles:
        AI_group_dict[index] = page

# %%
dist_mat_dict, avg_dist_dict, disconnection_dict = get_distances(P_nd,AI_group_dict,topic_groups_dict,old_to_new_idx,K=100,convert_indices=True)

# %%
avg_dist_dict

# %%
disconnection_dict

# %%
for topic,pages in topic_groups_dict.items():
    print(f'{len(pages)} pages in our network belong to the {topic} topic group.')

# %% [markdown]
# The top 10 PageRank pages in AI 12/2/26 are Harvard University,: Forbe, : I, g: Artificial intellige, ng: University of Washin, ing: Biosemi, hing: Mathematical and theoretical b, ching: Computer , rching: Oxford Universi, and arching: Bygon. The number of pages in our network that belong to each of these groups ranges from 1 to 9, with the highest being Biosemiotics.
# 
# The AI topic group is connected to every page belonging to each of these topic groups, ie there are no disconnected webpages between these groups. AI is most closely connected to its own topic, with an average distance of 1.95. In close second are Oxford University Press, Bygones Museum, Forbes, and Computer Science, with average distances of about 2 links. AI is least connected with Biosemiotics, which is also the largest topic group. es Museum


