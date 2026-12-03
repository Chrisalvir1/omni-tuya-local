"""Port aiobotocore 3.10.0's async overrides to Botocore 1.44.18.

The retry flag is now unconditional upstream. Preserve async sleeps/checkers,
forward operation_name, copy caller conditions, and honor the login token region.
"""
import ast
from pathlib import Path
import sys

root = Path(sys.argv[1])
project = root / 'pyproject.toml'
text = project.read_text()
if 'botocore >= 1.43.115, < 1.43.118' not in text:
    raise SystemExit('Expected unmodified aiobotocore 3.10.0')
project.write_text(text.replace('botocore >= 1.43.115, < 1.43.118', 'botocore == 1.44.18+omni.1').replace('python-dateutil >= 2.1, < 3.0.0', 'python-dateutil >= 4, < 5'))
package = root / 'aiobotocore'
p = package / '__init__.py'
p.write_text(p.read_text().replace("'3.10.0'", "'3.10.0+omni.1'"))
p = package / 'signers.py'
s = p.read_text().replace('            context=context,\n        )\n\n        if response is not None:', '            context=context,\n            operation_name=operation_name,\n        )\n\n        if response is not None:')
# Only the top-level generate_presigned_post takes the caller-owned Conditions.
s = s.replace('    conditions = Conditions', '    conditions = Conditions.copy() if Conditions is not None else None')
p.write_text(s)
p = package / 'credentials.py'
s = p.read_text().replace("        async with self._client_creator(\n            'signin',\n            config=config,\n        ) as client:", "        client_kwargs = {'config': config}\n        if sign_in_region := token.get('signInRegion'):\n            client_kwargs['region_name'] = sign_in_region\n        async with self._client_creator('signin', **client_kwargs) as client:")
p.write_text(s)
p = package / 'retries/standard.py'
s = p.read_text().replace('    NEW_RETRIES_ENABLED,\n', '').replace('    ThrottledRetryableChecker,\n', '    ThrottledRetryableChecker,\n    ThrottlingStatusCodeChecker,\n').replace('                ThrottledRetryableChecker(),\n', '                ThrottledRetryableChecker(),\n                ThrottlingStatusCodeChecker(),\n')
class UnconditionalRetries(ast.NodeTransformer):
    def visit_If(self, node):
        self.generic_visit(node)
        if isinstance(node.test, ast.Name) and node.test.id == 'NEW_RETRIES_ENABLED':
            return node.body
        return node
p.write_text(ast.unparse(ast.fix_missing_locations(UnconditionalRetries().visit(ast.parse(s)))) + '\n')
