import numpy as np
from sklearn.decomposition import FastICA
from sklearn.preprocessing import StandardScaler

def _matrix(rows):
    matrix = np.asarray([r['probes'] for r in rows], dtype=float)
    if matrix.ndim != 2 or matrix.shape[1] != 3:
        raise ValueError('三路读数缺失，无法判别探头串线')
    return matrix

def separable(rows):
    """三路能否区分：标准化后基线矩阵必须满秩（秩=3）。

    探头串线时三路读数成比例，中心化后秩不足 3，FastICA 仍可能输出分数，
    但该分数没有判别意义，必须停判而不是照常给分。
    """
    matrix = _matrix(rows)
    centered = matrix - matrix.mean(axis=0)
    return int(np.linalg.matrix_rank(centered)) >= 3

def calculate(data):
    matrix=_matrix(data['baseline'])
    if np.linalg.matrix_rank(matrix - matrix.mean(axis=0)) < 3:
        raise ValueError('三路基线成比例无法区分，疑似探头串线，请停判并开检修单')
    train,test=matrix[:-12],matrix[-12:]
    scale=StandardScaler().fit(train)
    model=FastICA(n_components=3, whiten='unit-variance', random_state=24,max_iter=1400,tol=.001)
    model.fit(scale.transform(train))
    detection=np.max(np.abs(model.transform(scale.transform(test))),axis=1)
    query=model.transform(scale.transform([data['target']['probes']]))[0]
    return {'score':round(float(max(abs(query))),4),'cutoff':round(float(np.quantile(detection,.95)),4),
            'components':query.round(4).tolist(),'baseline':len(matrix),'held_out':len(test)}
