# %% [markdown]
# Create a function to make a random sample of matrices with the size, and number of links, and sample size as parameters, and return the mean subdominant value of that sample.

# %%
import numpy as np
RANDOM_SEED = 42
rng = np.random.default_rng(RANDOM_SEED)

def get_mean_subdominant_value(n, links, sample_size):
    sampled_subdominant_values = []

    for _ in range(sample_size):
        P = np.zeros((n, n))

        for i in range(n):
            row = np.zeros(n)

            possible_indices = np.delete(np.arange(n), i)
            indices = rng.choice(possible_indices, links, replace=False)

            row[indices] = 1 / links
            P[i] = row

        alpha = 0.85
        P = alpha * P + (1 - alpha) / n

        eigenvalues = np.linalg.eigvals(P.T)
        subdominant_value = sorted(np.abs(eigenvalues))[-2]
        sampled_subdominant_values.append(subdominant_value)

    return np.mean(sampled_subdominant_values)

# %% [markdown]
# Test the subdominant values as a function of the size of the matrix, with the links as a fixed value.

# %%
MIN_SIZE = 10
MAX_SIZE = 100
STEP_SIZE_N = 1
LINKS = 6
SAMPLE_SIZE_N = 10

mean_subdominant_values_f_n = []

for n in range(MIN_SIZE, MAX_SIZE, STEP_SIZE_N):
    mean_subdominant_value = get_mean_subdominant_value(n, LINKS, SAMPLE_SIZE_N)
    mean_subdominant_values_f_n.append(mean_subdominant_value)

print(mean_subdominant_values_f_n)

# %% [markdown]
# Graph the the subdominant values as a function of the size of the matrix. 
# 
# > Note a smaller subdominant value means the markov chain converges faster
# 
# Here we see that as the size increases, the subdominant value seems to approach a value. We also see that as the size increases, the subdominat value also increases, which means that the markov chain converges slower as the size increases.

# %%
import matplotlib.pyplot as plt

sizes = np.arange(MIN_SIZE, MAX_SIZE, STEP_SIZE_N)

plt.plot(sizes, mean_subdominant_values_f_n, marker='o')
plt.xlabel("Matrix size (N)")
plt.ylabel("Mean subdominant eigenvalue magnitude")
plt.title("Matrix size vs. subdominant eigenvalue")
plt.grid()
plt.show()

# %% [markdown]
# Next we can test how the subdominant value changes as a function of the number of links in each row.

# %%
MIN_LINKS = 1
MAX_LINKS = 99
STEP_SIZE_L = 1
SIZE = 100
SAMPLE_SIZE_L = 10

mean_subdominant_values_f_l = []

for links in range(MIN_LINKS, MAX_LINKS, STEP_SIZE_L):
    mean_subdominant_value = get_mean_subdominant_value(SIZE, links, SAMPLE_SIZE_L)
    mean_subdominant_values_f_l.append(mean_subdominant_value)

print(mean_subdominant_values_f_l)

# %% [markdown]
# Again we can graph the results.
# 
# We can see that as the number of links increases, the subdominant value decreases, which means the markov chain converges faster as the number of links increases.

# %%
import matplotlib.pyplot as plt

sizes = np.arange(MIN_LINKS, MAX_LINKS, STEP_SIZE_L)

plt.plot(sizes, mean_subdominant_values_f_l, marker='o')
plt.xlabel("Number of links")
plt.ylabel("Mean subdominant eigenvalue magnitude")
plt.title("Links vs. subdominant eigenvalue")
plt.grid()
plt.show()

# %%



