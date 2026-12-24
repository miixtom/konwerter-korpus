// Czas i wynik modelu układu strony w libonnxruntime.so z AAR Androida (przez linker Androida na maszynie ARM).
//   bench <model.onnx> <cpu|xnn> <powtórzenia> <wynik.bin> <wejście.f32>...   (wejście: 1×3×800×608)
#include <onnxruntime_cxx_api.h>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <algorithm>
#include <unordered_map>
int main(int c, char** a) {
  try {
    Ort::Env env(ORT_LOGGING_LEVEL_ERROR, "b"); Ort::SessionOptions o; o.SetIntraOpNumThreads(1); o.SetInterOpNumThreads(1);
    if (!strcmp(a[2], "xnn")) o.AppendExecutionProvider("XNNPACK", {{"intra_op_num_threads", "1"}});
    Ort::Session s(env, a[1], o); Ort::AllocatorWithDefaultOptions al;
    auto in = s.GetInputNameAllocated(0, al); std::vector<std::string> on; for (size_t i = 0; i < s.GetOutputCount(); i++) on.push_back(s.GetOutputNameAllocated(i, al).get());
    std::vector<const char*> op; for (auto& x : on) op.push_back(x.c_str()); const char* ip = in.get(); int64_t d[4] = {1, 3, 800, 608};
    auto m = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault); std::vector<double> t; std::ofstream w(a[4], std::ios::binary);
    for (int r = 0; r < atoi(a[3]) + 1; r++) for (int k = 5; k < c; k++) {
      std::vector<float> x(3 * 800 * 608); std::ifstream f(a[k], std::ios::binary); f.read((char*)x.data(), x.size() * 4);
      auto v = Ort::Value::CreateTensor<float>(m, x.data(), x.size(), d, 4); auto t0 = std::chrono::steady_clock::now();
      auto y = s.Run(Ort::RunOptions{nullptr}, &ip, &v, 1, op.data(), op.size());
      if (r) t.push_back(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
      else for (auto& q : y) w.write((char*)q.GetTensorData<float>(), q.GetTensorTypeAndShapeInfo().GetElementCount() * 4);
    }
    std::sort(t.begin(), t.end()); printf("min %.0f ms, mediana %.0f ms\n", t[0], t[t.size() / 2]);
  } catch (std::exception& e) { printf("BLAD %s\n", e.what()); return 1; }
}
