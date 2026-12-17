from pathlib import Path


def get_domains_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent / 'domains'


def get_available_domains() -> list[str]:
    root = get_domains_root()
    if not root.exists():
        return []
    domains = []
    for item in root.iterdir():
        if not item.is_dir():
            continue
        if item.name.startswith('.') or item.name.startswith('_'):
            continue
        domains.append(item.name)
    return sorted(domains)


def domain_exists(domain_name: str) -> bool:
    return domain_name in get_available_domains()


def get_domain_path(domain_name: str) -> Path:
    if not domain_exists(domain_name):
        raise ValueError(f"Domain not found: {domain_name}")
    return get_domains_root() / domain_name
