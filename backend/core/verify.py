import torch
import numpy as np
from backend.core.config import get_settings
from backend.core.registry import (
    attack_registry, adapter_registry,
    loader_registry, evaluator_registry,
)

# Trigger all registrations
import backend.loaders.pytorch_model_loader
import backend.loaders.torchvision_dataset_loader
import backend.adapters.image_adapter
import backend.attacks.fgsm_attack
import backend.attacks.pgd_attack
import backend.evaluators.robustness_evaluator


def verify_cuda() -> None:
    print(f"PyTorch version : {torch.__version__}")
    print(f"CUDA available  : {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU             : {torch.cuda.get_device_name(0)}")
        print(f"VRAM            : {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")


def verify_registries() -> None:
    print(f"\nRegistries")
    print(f"  Loaders    : {loader_registry.available()}")
    print(f"  Adapters   : {adapter_registry.available()}")
    print(f"  Attacks    : {attack_registry.available()}")
    print(f"  Evaluators : {evaluator_registry.available()}")


def verify_full_pipeline() -> None:
    print(f"\nRunning full pipeline (256 samples)...")
    settings = get_settings()

    from backend.adapters.image_adapter import ImageAdapter
    from backend.loaders.torchvision_dataset_loader import TorchvisionDatasetLoader
    from backend.evaluators.robustness_evaluator import RobustnessEvaluator
    from backend.reports.report_generator import ReportGenerator

    # Load data
    _, test_loader = TorchvisionDatasetLoader(settings).load()
    x_list, y_list = [], []
    for x_batch, y_batch in test_loader:
        x_list.append(x_batch.numpy())
        y_list.append(y_batch.numpy())
        if sum(len(x) for x in x_list) >= 256:
            break
    x = np.concatenate(x_list)[:256]
    y = np.concatenate(y_list)[:256]

    # Build ART classifier
    adapter    = ImageAdapter(settings)
    adapter.load_model()
    classifier = adapter.get_art_classifier()
    evaluator  = RobustnessEvaluator()
    reporter   = ReportGenerator(settings)

    all_results = []
    all_metrics = []

    # Run every enabled attack from config — zero hardcoding
    for attack_name in settings.attack.enabled:
        print(f"\n{'─'*50}")
        attack  = attack_registry.get(attack_name)(settings)
        result  = attack.run(classifier, x, y)
        metrics = evaluator.evaluate(result)
        all_results.append(result)
        all_metrics.append(metrics)

    # Generate report
    print(f"\n{'─'*50}")
    report_path = reporter.generate(all_results, all_metrics)

    # Print report summary
    import json
    with open(report_path) as f:
        report = json.load(f)

    print(f"\n{'═'*50}")
    print(f"  REPORT SUMMARY")
    print(f"{'═'*50}")
    print(f"  Job ID               : {report['job_id']}")
    print(f"  Timestamp            : {report['timestamp']}")
    print(f"  Model                : {report['config']['model']}")
    print(f"  Dataset              : {report['config']['dataset']}")
    print(f"  Overall Vulnerability: {report['summary']['overall_vulnerability']}")
    print(f"  Worst Attack         : {report['summary']['worst_attack']}")
    print(f"  Clean Accuracy       : {report['summary']['clean_accuracy']:.2%}")
    for attack in report['attacks']:
        print(f"\n  [{attack['attack'].upper()}]")
        print(f"    Adv Accuracy   : {attack['adversarial_accuracy']:.2%}")
        print(f"    Success Rate   : {attack['attack_success_rate']:.2%}")
        print(f"    Vulnerability  : {attack['vulnerability_score']}")
        print(f"    Saved samples  : {len(attack['saved_samples'])}")
    print(f"\n  Report path: {report_path}")
    print(f"{'═'*50}")


if __name__ == "__main__":
    verify_cuda()
    verify_registries()
    verify_full_pipeline()
