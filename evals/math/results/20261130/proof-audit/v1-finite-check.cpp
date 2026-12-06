#include <cstdint>
#include <cstdio>
#include <vector>
int main() {
    constexpr int N = 1000000;
    constexpr std::int64_t modulus = 1000000007;
    std::vector<std::int64_t> coeff(N + 1);
    std::vector<std::int64_t> recip(N + 1);
    recip[0] = 1;
    for (int m = 0; 2 * m * (m + 1) <= N; ++m) {
        const int t = 2 * m * (m + 1);
        const int j = 2 * m + 1;
        for (int k = 0; k <= N - t; ++k) {
            std::int64_t value = recip[k];
            if (k >= j) value -= recip[k - j];
            if (k >= 2 * j) value -= recip[k - 2 * j];
            if (value < 0) value += modulus;
            if (value < 0) value += modulus;
            recip[k] = value;
            coeff[t + k] += value;
            if (coeff[t + k] >= modulus) coeff[t + k] -= modulus;
        }
    }
    for (int n = 0; n <= N; ++n) {
        if (coeff[n] == 0) std::printf("%d\n", n);
    }
}
