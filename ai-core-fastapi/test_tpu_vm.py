import torch
import torch_xla
import torch_xla.core.xla_model as xm
import torch_xla.distributed.xla_multiprocessing as xmp
import torch_xla.debug.metrics as met
import sys
import os

def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def test_basic_tpu():
    print_section("TEST 1")
    
    try:
        device = xm.xla_device()
        print(f"TPU device: {device}")
        print(f"XLA device type: {xm.xla_device_hw(device)}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_pytorch_version():
    print_section("TEST 2")
    
    print(f"PyTorch: {torch.__version__}")
    print(f"torch_xla: {torch_xla.__version__}")
    print(f"Python: {sys.version}")
    print(f"PJRT_DEVICE: {os.environ.get('PJRT_DEVICE', 'Not set')}")
    print(f"TPU_NUM_DEVICES: {os.environ.get('TPU_NUM_DEVICES', 'Not set')}")

def test_simple_computation():
    print_section("TEST 3")
    
    try:
        device = xm.xla_device()
        
        x = torch.randn(3, 3).to(device)
        y = torch.randn(3, 3).to(device)
        
        print(f"X shape: {x.shape}")
        print(f"Y shape: {y.shape}")
        
        z = torch.matmul(x, y)
        xm.mark_step()
        
        print(f"Result shape: {z.shape}")
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_model_load():
    print_section("TEST 4")
    
    try:
        device = xm.xla_device()
        
        model = torch.nn.Linear(10, 5).to(device)
        print(f"Model created")
        
        input_tensor = torch.randn(2, 10).to(device)
        output = model(input_tensor)
        xm.mark_step()
        
        print(f"Input shape: {input_tensor.shape}")
        print(f"Output shape: {output.shape}")
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_transformers_compatibility():
    print_section("TEST 5")
    
    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM
        
        print("Transformers imported")
        
        model_name = "gpt2"
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        print(f"Tokenizer loaded: {model_name}")
        
        device = xm.xla_device()
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.bfloat16
        )
        print(f"Model loaded: {model_name}")
        print(f"Model dtype: {model.dtype}")
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_memory():
    print_section("TEST 6")
    
    try:
        device = xm.xla_device()
        
        size = 1000
        large_tensor = torch.randn(size, size).to(device)
        xm.mark_step()
        
        print(f"Tensor created: {size}x{size}")
        print(f"Memory allocated: {size*size*4/1024/1024:.2f} MB")
        
        print("\nXLA Metrics:")
        print(met.metrics_report())
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_gradient_computation():
    print_section("TEST 7")
    
    try:
        device = xm.xla_device()
        
        model = torch.nn.Sequential(
            torch.nn.Linear(10, 20),
            torch.nn.ReLU(),
            torch.nn.Linear(20, 5)
        ).to(device)
        
        optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
        
        input_tensor = torch.randn(4, 10).to(device)
        target = torch.randn(4, 5).to(device)
        
        output = model(input_tensor)
        loss = torch.nn.functional.mse_loss(output, target)
        
        loss.backward()
        xm.optimizer_step(optimizer)
        xm.mark_step()
        
        print(f"Forward + backward pass completed")
        print(f"Loss: {loss.item():.4f}")
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_multicore():
    print_section("TEST 8")
    
    try:
        world_size = xm.xrt_world_size()
        ordinal = xm.get_ordinal()
        
        print(f"World size: {world_size}")
        print(f"Current ordinal: {ordinal}")
        print(f"Master ordinal: {xm.is_master_ordinal()}")
        
        if world_size == 8:
            print("TPU v4-8 detected: 8 cores")
        else:
            print(f"Warning: Expected 8 cores, found {world_size}")
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def run_all_tests():
    print("\n" + "="*60)
    print("  DEBUG TPU v4-8")
    print("="*60)
    
    tests = [
        ("Basic TPU", test_basic_tpu),
        ("PyTorch Version", test_pytorch_version),
        ("Simple Computation", test_simple_computation),
        ("Model Load", test_model_load),
        ("Transformers", test_transformers_compatibility),
        ("Memory", test_memory),
        ("Gradient", test_gradient_computation),
        ("Multi-Core", test_multicore),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"\nTest '{test_name}' crashed: {e}")
            import traceback
            traceback.print_exc()
            results[test_name] = False
    
    print_section("SUMMARY")
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total}")
    
    if passed == total:
        print("\nAll tests passed")
    else:
        print("\nSome tests failed")
    
    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)