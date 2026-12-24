// Czas i wynik modelu układu strony w libonnxruntime.so z AAR Androida (przez linker Androida na maszynie ARM).
//   bench <model.onnx> <cpu|xnn> <powtórzenia> <wynik.bin> <sesje> <wątki> <wejście.f32>...   (wejście: 1×3×800×608)
// Wątki biorą wolną sesję z puli; cpu: sesja obsługuje kilka wątków naraz, xnn: jeden.
#include <onnxruntime_cxx_api.h>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <algorithm>
#include <mutex>
#include <condition_variable>
#include <thread>
#include <memory>
#include <string>
typedef std::chrono::steady_clock Z;
static double ms(Z::time_point a) { return std::chrono::duration<double, std::milli>(Z::now() - a).count(); }
static long kb(const char* k) { std::ifstream f("/proc/self/status"); std::string l; while (std::getline(f, l)) if (!l.compare(0, strlen(k), k)) return atol(l.c_str() + strlen(k) + 1); return 0; }
int main(int c, char** a) {
  try {
    int reps = atoi(a[3]), ns = atoi(a[5]), nt = atoi(a[6]); bool xnn = !strcmp(a[2], "xnn"); long m0 = kb("VmRSS");
    Ort::Env env(ORT_LOGGING_LEVEL_ERROR, "b"); Ort::SessionOptions o; o.SetIntraOpNumThreads(1); o.SetInterOpNumThreads(1);
    if (xnn) o.AppendExecutionProvider("XNNPACK", {{"intra_op_num_threads", "1"}});
    auto t0 = Z::now(); std::vector<std::unique_ptr<Ort::Session>> ss; for (int i = 0; i < ns; i++) ss.push_back(std::make_unique<Ort::Session>(env, a[1], o)); double start = ms(t0);
    Ort::AllocatorWithDefaultOptions al; auto in = ss[0]->GetInputNameAllocated(0, al); std::vector<std::string> on;
    for (size_t i = 0; i < ss[0]->GetOutputCount(); i++) on.push_back(ss[0]->GetOutputNameAllocated(i, al).get());
    std::vector<const char*> op; for (auto& x : on) op.push_back(x.c_str()); const char* ip = in.get();
    int nf = c - 7; std::vector<std::vector<float>> xs, ys(nf); for (int k = 0; k < nf; k++) { xs.emplace_back(3 * 800 * 608); std::ifstream f(a[7 + k], std::ios::binary); f.read((char*)xs[k].data(), xs[k].size() * 4); }
    std::mutex mx; std::condition_variable cv; std::vector<int> wolne; for (int i = 0; i < ns; i++) wolne.push_back(i); std::vector<double> t, czek; int nast = 0; bool rozne = false;
    auto praca = [&]() { for (;;) { int j, s; auto tw = Z::now(); { std::unique_lock<std::mutex> l(mx); if (nast >= nf * (reps + 1)) return; j = nast++; if (xnn) { cv.wait(l, [&] { return !wolne.empty(); }); s = wolne.back(); wolne.pop_back(); } else s = 0; }
        double w = ms(tw); int64_t d[4] = {1, 3, 800, 608}; auto m = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault); auto& x = xs[j % nf];
        auto v = Ort::Value::CreateTensor<float>(m, x.data(), x.size(), d, 4); auto tr = Z::now(); auto y = ss[s]->Run(Ort::RunOptions{nullptr}, &ip, &v, 1, op.data(), op.size()); double r = ms(tr);
        std::vector<float> z; for (auto& q : y) { auto p = q.GetTensorData<float>(); z.insert(z.end(), p, p + q.GetTensorTypeAndShapeInfo().GetElementCount()); }
        std::lock_guard<std::mutex> l(mx); if (xnn) { wolne.push_back(s); cv.notify_one(); } if (j >= nf) { t.push_back(r); czek.push_back(w); } auto& q = ys[j % nf]; if (q.empty()) q = z; else if (q != z) rozne = true; } };
    auto tp = Z::now(); std::vector<std::thread> th; for (int i = 0; i < nt; i++) th.emplace_back(praca); for (auto& x : th) x.join(); double razem = ms(tp);
    std::ofstream w(a[4], std::ios::binary); for (auto& q : ys) w.write((char*)q.data(), q.size() * 4);
    std::sort(t.begin(), t.end()); std::sort(czek.begin(), czek.end());
    printf("min %.0f ms, mediana %.0f ms, %.1f stron/s, start %.0f ms, pamiec +%ld MB, powtorzenia %s\n", t[0], t[t.size() / 2], nf * (reps + 1) * 1000 / razem, start, (kb("VmHWM") - m0) / 1024, rozne ? "ROZNE" : "identyczne");
  } catch (std::exception& e) { printf("BLAD %s\n", e.what()); return 1; }
}
