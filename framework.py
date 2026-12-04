import numpy as np
import pm4py
from pm4py.algo.discovery.inductive import variants as im_variants
from pm4py.objects.log.importer.xes import importer as xes_importer
from pm4py.algo.discovery.inductive import algorithm as inductive_miner
from pm4py.algo.discovery.inductive import variants
from pm4py.visualization.petri_net import visualizer as pn_visualizer
from pm4py.objects.conversion.process_tree import converter as pt_converter
from pm4py.visualization.process_tree import visualizer as pt_vis_factory
from pm4py.objects.log.obj import EventLog
from pm4py.algo.filtering.log.attributes import attributes_filter
from pm4py.algo.conformance.tokenreplay import algorithm as token_replay
from pm4py.algo.evaluation.replay_fitness import algorithm as replay_fitness_evaluator
from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
from pm4py.algo.evaluation.precision import algorithm as precision_evaluator
from pm4py.algo.evaluation.generalization import algorithm as generalization_evaluator
from pm4py.objects.log.util import sampling
from pm4py.statistics.variants.log import get as variants_get

from itertools import combinations
import math
from scipy.stats import norm
import re

import os
import platform
import subprocess
import shutil

class Data:
    noise_threshold = 0.2
    framework = "java -jar entropia\\jbpt-pm-entropia-1.7.jar" if platform.system() == "Windows" \
        else "java -jar entropia/jbpt-pm-entropia-1.7.jar"

    def __init__(self, log=None):
        self.log = log
        # default values
        self.attr_bool = []
        self.attr_num = {}

        # computation values
        self.attribute_keys_b = []
        self.attribute_keys_n = {}

        self.auto_eval_result = None

        self.bool_attr = None
        self.num_attr = None

        self.powerset_list = None
        self.net_fitness_list = None
        self.entropia_list = None

    def clear_data(self):
        self.attribute_keys_b = []
        self.attribute_keys_n = {}
        self.auto_eval_result = None
        self.powerset_list = None
        self.net_fitness_list = None
        self.bool_attr = None
        self.num_attr = None


def import_xes(path):
    try:
        log = xes_importer.apply(path)
        return log
    except Exception as e:
        print(e)
        return None


def get_attribute_names(log: EventLog, get_numeric_attr=True,
                        get_boolean_attr=True, get_protected_attr=False,
                        get_other_types=False):
    if len(log) == 0:
        return []

    main_types = []
    other_types = ["@@case_index", "case", "concept:name"]
    first_trace = log[0]
    for key in first_trace.attributes.keys():
        v = first_trace.attributes[key]
        if isinstance(v, bool):
            if key == "protected" and get_protected_attr:
                main_types.append(key)
            if get_boolean_attr and key != "protected":
                main_types.append(key)
        elif isinstance(v, int):
            if key in other_types and get_other_types:
                main_types.append(key)
            if get_numeric_attr and key not in other_types:
                main_types.append(key)

    return main_types


def get_median(log, attribute_key):
    if len(log) == 0:
        return 0
    v = log[0].attributes[attribute_key]
    if isinstance(v, bool):
        return 0
    values = sorted([trace.attributes[attribute_key] for trace in log])
    val_len = int(len(values))
    if val_len % 2 != 0:
        return values[int(val_len/2)]
    else:
        return (values[int(val_len/2 - 1)] + values[int(val_len/2)])/2


def is_a_boolean_attr(log, attr):
    return isinstance(log[0].attributes[attr], bool) if len(log) else False

def get_filtered_log_boolean(log, attribute_key):
    true_filtered_log = EventLog()
    false_filtered_log = EventLog()
    if len(log) == 0:
        return true_filtered_log, false_filtered_log
    v = log[0].attributes[attribute_key]
    if is_a_boolean_attr(log, attribute_key):
        for trace in log:
            if trace.attributes[attribute_key]:
                true_filtered_log.append(trace)
            else:
                false_filtered_log.append(trace)

    return true_filtered_log, false_filtered_log

def get_filtered_log_num_threshold(log, attribute_key, thr):
    lt_filtered_log = EventLog()
    ht_filtered_log = EventLog()
    if len(log) == 0:
        return lt_filtered_log, ht_filtered_log
    v = log[0].attributes[attribute_key]
    if not is_a_boolean_attr(log, attribute_key):
        for trace in log:
            if trace.attributes[attribute_key] < thr:
                lt_filtered_log.append(trace)
            else:
                ht_filtered_log.append(trace)
    return lt_filtered_log, ht_filtered_log

def get_petri_net(log):
    noise_threshold = Data.noise_threshold
    parameters = {"noise_threshold": noise_threshold}
    tree = inductive_miner.apply(log, variant=inductive_miner.Variants.IMf, parameters=parameters)

    net, im, fm = pt_converter.apply(tree)

    return net, im, fm

def fitness_replay(log, net, im, fm):
    fitness = replay_fitness_evaluator.apply(
        log, net, im, fm,
        variant=replay_fitness_evaluator.Variants.TOKEN_BASED
    )
    return fitness

def get_petri_net_image(net, im, fm):
    if platform.system() == "Windows":
        os.environ["PATH"] += os.pathsep + r"C:\Program Files\Graphviz\bin"
    parameters = {pn_visualizer.Variants.WO_DECORATION.value.Parameters.FORMAT: "png"}
    gviz = pn_visualizer.apply(net, im, fm, parameters=parameters)
    return gviz.pipe(format="png")

def save_petri_net_image(net, im, fm, path):
    parameters = {pn_visualizer.Variants.WO_DECORATION.value.Parameters.FORMAT: "png"}
    gviz = pn_visualizer.apply(net, im, fm, parameters=parameters)
    gviz.render(outfile=path, format="png", cleanup=True)


def get_p_value(n1, n2, per1, per2, single_tail=True):
    prob1 = per1/100
    prob2 = per2/100
    prob_c = (prob1*n1 + prob2*n2)/(n1 + n2)
    s_err = math.sqrt(prob_c*(1 - prob_c)*(1/n1 + 1/n2))
    if s_err == 0:
        return 1.0
    z = (prob2 - prob1)/s_err
    p_val_2tail = 2*(1-norm.cdf(z))
    p_val = 1 - norm.cdf(z)
    return float(p_val) if single_tail else float(p_val_2tail)


def fitness_eval_p_val_b(log, attribute_key):
    log_t, log_f = get_filtered_log_boolean(attribute_key=attribute_key, log=log)
    net_t, im_t, fm_t = get_petri_net(log_t)
    net_f, im_f, fm_f = get_petri_net(log_f)
    t_image = get_petri_net_image(net_t, im_t, fm_t)
    f_image = get_petri_net_image(net_f, im_f, fm_f)
    fitness_tt = fitness_replay(log_t, net_t, im_t, fm_t)
    fitness_tf = fitness_replay(log_t, net_f, im_f, fm_f)
    fitness_ft = fitness_replay(log_f, net_t, im_t, fm_t)
    fitness_ff = fitness_replay(log_f, net_f, im_f, fm_f)
    if fitness_tf['perc_fit_traces'] < fitness_ft['perc_fit_traces']:
        p_val = get_p_value(len(log_t), len(log_f), fitness_tf['perc_fit_traces'], fitness_ft['perc_fit_traces'])
        return fitness_tt, fitness_tf, fitness_ft, fitness_ff, p_val, True, t_image, f_image
    else:
        p_val = get_p_value(len(log_f), len(log_t), fitness_ft['perc_fit_traces'], fitness_tf['perc_fit_traces'])
        return fitness_tt, fitness_tf, fitness_ft, fitness_ff, p_val, False, t_image, f_image


def fitness_eval_p_val_n(log, attribute_key, thr):
    log_l, log_h = get_filtered_log_num_threshold(attribute_key=attribute_key, log=log, thr=thr)
    net_l, im_l, fm_l = get_petri_net(log_l)
    net_h, im_h, fm_h = get_petri_net(log_h)
    l_image = get_petri_net_image(net_l, im_l, fm_l)
    h_image = get_petri_net_image(net_h, im_h, fm_h)
    fitness_ll = fitness_replay(log_l, net_l, im_l, fm_l)
    fitness_lh = fitness_replay(log_l, net_h, im_h, fm_h)
    fitness_hl = fitness_replay(log_h, net_l, im_l, fm_l)
    fitness_hh = fitness_replay(log_h, net_h, im_h, fm_h)
    if fitness_lh['perc_fit_traces'] < fitness_hl['perc_fit_traces']:
        p_val = get_p_value(len(log_l), len(log_h), fitness_lh['perc_fit_traces'], fitness_hl['perc_fit_traces'])
        return fitness_ll, fitness_lh, fitness_hl, fitness_hh, p_val, True, l_image, h_image
    else:
        p_val = get_p_value(len(log_h), len(log_l), fitness_hl['perc_fit_traces'], fitness_lh['perc_fit_traces'])
        return fitness_ll, fitness_lh, fitness_hl, fitness_hh, p_val, False, l_image, h_image


def seq_fitness_evaluator_p_val(log, attribute_keys_b, attribute_keys_n: dict, p_value=0.01):
    my_attr_b = {}
    my_attr_n = {}
    fitness_b = {}
    fitness_n = {}
    p_val_b = {}
    p_val_n = {}
    img_b = {}
    img_n = {}
    for attr in attribute_keys_b:
        if is_a_boolean_attr(log, attr):
            fitness_tt, fitness_tf, fitness_ft, fitness_ff, p_val, attr_val, t_image, f_image \
                = fitness_eval_p_val_b(log, attribute_key=attr)
            fitness_b[attr] = (fitness_tt, fitness_tf, fitness_ft, fitness_ff)
            p_val_b[attr] = p_val
            img_b[attr] = (t_image, f_image)
            if p_val <= p_value:
                my_attr_b[attr] = attr_val

    for attr, thr in attribute_keys_n.items():
        if not is_a_boolean_attr(log, attr):
            fitness_ll, fitness_lh, fitness_hl, fitness_hh, p_val, attr_val, l_image, h_image \
                = fitness_eval_p_val_n(log, attribute_key=attr, thr=thr)
            fitness_n[attr] = (fitness_ll, fitness_lh, fitness_hl, fitness_hh)
            p_val_n[attr] = p_val
            img_n[attr] = (l_image, h_image)
            if p_val <= p_value:
                my_attr_n[attr] = (attr_val, thr)

    print(my_attr_b)
    print(my_attr_n)
    return my_attr_b, my_attr_n, fitness_b, fitness_n, p_val_b, p_val_n, img_b, img_n

def dict_powerset(dic, min_elem=1, max_elem=0):
    max_elem = len(dic) if max_elem <= 0 or max_elem > len(dic) else max_elem
    listed_dict = list(dic.items())
    powerset_list = []
    for i in range(min_elem, max_elem + 1):
        for com in combinations(listed_dict, i):
            powerset_list.append(dict(com))

    return powerset_list

def get_filtered_log_biased(log, attribute_keys_b: dict, attribute_keys_n: dict):
    biased_filtered_log = EventLog()
    unbiased_filtered_log = EventLog()
    if len(log) == 0:
        return biased_filtered_log, unbiased_filtered_log

    for trace in log:
        can_insert_biased = True
        for attribute_key, val in attribute_keys_b.items():
            if trace.attributes[attribute_key] != attribute_keys_b[attribute_key]:
                can_insert_biased = False
        for attribute_key, val in attribute_keys_n.items():
            if not val[0] and trace.attributes[attribute_key] < val[1]:
                can_insert_biased = False
            elif val[0] and trace.attributes[attribute_key] >= val[1]:
                can_insert_biased = False
        if can_insert_biased:
            biased_filtered_log.append(trace)

        can_insert_unbiased = True
        for attribute_key, val in attribute_keys_b.items():
            if trace.attributes[attribute_key] == attribute_keys_b[attribute_key]:
                can_insert_unbiased = False
        for attribute_key, val in attribute_keys_n.items():
            if not val[0] and trace.attributes[attribute_key] >= val[1]:
                can_insert_unbiased = False
            elif val[0] and trace.attributes[attribute_key] < val[1]:
                can_insert_unbiased = False
        if can_insert_unbiased:
            unbiased_filtered_log.append(trace)

    return biased_filtered_log, unbiased_filtered_log

def fitness_evaluator_2log(log_1, log_2):
    net_1, im_1, fm_1 = get_petri_net(log_1)
    net_2, im_2, fm_2 = get_petri_net(log_2)
    fitness_11 = fitness_replay(log_1, net_1, im_1, fm_1)
    fitness_12 = fitness_replay(log_1, net_2, im_2, fm_2)
    fitness_21 = fitness_replay(log_2, net_1, im_1, fm_1)
    fitness_22 = fitness_replay(log_2, net_2, im_2, fm_2)
    return net_1, im_1, fm_1, net_2, im_2, fm_2, fitness_11, fitness_12, fitness_21, fitness_22

def get_filtered_log_boolean_biased_all_cases(log, attribute_keys_b: dict, attribute_keys_n: dict,
                                              min_elem=2, max_elem=0):
    powerset_list = dict_powerset(attribute_keys_b | attribute_keys_n, min_elem=min_elem, max_elem=max_elem)
    net_fitness_list = []
    for biased_attr in powerset_list:
        biased_attr_b = {}
        biased_attr_n = {}
        for attr, val in biased_attr.items():
            if isinstance(val, bool):
                biased_attr_b[attr] = val
            elif isinstance(val, tuple):
                biased_attr_n[attr] = val
        biased_filtered_log, unbiased_filtered_log = get_filtered_log_biased(log, biased_attr_b, biased_attr_n)
        net_fitness_list.append(fitness_evaluator_2log(biased_filtered_log, unbiased_filtered_log))

    return powerset_list, net_fitness_list

def compare_models_silent(relevant_model_path, retrieved_model_path, metric):
    option = f"{metric} -s -rel={relevant_model_path} -ret={retrieved_model_path}"
    p = subprocess.run(f"{Data.framework} {option}", shell=True, capture_output=True, text=True)
    try:
        value = round(float(str(p.stdout)), 3)
        return value
    except Exception as e:
        print(e)
        return 0.0

def compare_nets(net_1, im_1, fm_1, net_2, im_2, fm_2, model_1, model_2):
    save_pnml_model(net_1, im_1, fm_1, model_1)
    save_pnml_model(net_2, im_2, fm_2, model_2)
    emp = compare_models_silent(model_1, model_2, "-emp")
    emr = compare_models_silent(model_1, model_2, "-emr")
    return {"emp" : emp, "emr" : emr}

def create_temp_folder():
    os.makedirs("./temp", exist_ok=True)

def create_folder(path):
    os.makedirs(path, exist_ok=True)

def clear_temp_folder():
    if os.path.exists("./temp"):
        shutil.rmtree("./temp")

def save_pnml_model(net, im, fm, path, subs="default"):
    pm4py.write_pnml(net, im, fm, path)
    if subs == "default":
        s = open(path).read()
        s = re.sub(r'(<transition id="[^"]+">)\s*<name>\s*<text>(?:skip|tau\w*|init_loop)_\d+</text>\s*</name>(\s*<toolspecific[^>]*\$invisible\$)', r'\1\2', s)
        open(path, "w").write(s)
    elif subs == "tau":
        s = open(path).read()
        s = re.sub(r'(<transition id="[^"]+">)\s*<name>\s*<text>(?:skip|tau\w*|init_loop)_\d+</text>\s*</name>(\s*<toolspecific[^>]*\$invisible\$)', r'\1tau\2', s)
        open(path, "w").write(s)

def export_csv(data: Data, path, export_entropia=False):
    attributes_col = ["attributes"] + [str(i) for i in data.powerset_list for _ in range(4)]
    log_type_col = ["log_type"]
    net_type_col = ["net_type"]
    print(len(data.net_fitness_list))
    for i in range(len(data.net_fitness_list)):
        log_type_col.append("biased")
        net_type_col.append("biased")

        log_type_col.append("biased")
        net_type_col.append("unbiased")

        log_type_col.append("unbiased")
        net_type_col.append("biased")

        log_type_col.append("unbiased")
        net_type_col.append("unbiased")

    perc_fit_traces_col = ["perc_fit_traces"] + [data.net_fitness_list[i][j]["perc_fit_traces"]
                                                 for i in range(len(data.net_fitness_list))
                                                 for j in range(6, 10)]
    average_trace_fitness_col = ["average_trace_fitness"] + [data.net_fitness_list[i][j]["perc_fit_traces"]
                                                 for i in range(len(data.net_fitness_list))
                                                 for j in range(6, 10)]
    log_fitness_col = ["log_fitness"] + [data.net_fitness_list[i][j]["perc_fit_traces"]
                                                 for i in range(len(data.net_fitness_list))
                                                 for j in range(6, 10)]
    pn_folder_col = ["pn_folder"] + [f"pn_{i}" for i in range(len(data.powerset_list)) for _ in range(4)]
    if export_entropia:
        emp_col = ["emp"] + [val["emp"] for val in data.entropia_list for _ in range(4)]
        emr_col = ["emr"] + [val["emr"] for val in data.entropia_list for _ in range(4)]
        np.savetxt(f"{path}/results.csv", [r for r in zip(attributes_col, log_type_col, net_type_col,
                                                    perc_fit_traces_col, average_trace_fitness_col, log_fitness_col,
                                                    pn_folder_col, emp_col, emr_col)], delimiter=';', fmt='%s')
    else:
        np.savetxt(f"{path}/results.csv", [r for r in zip(attributes_col, log_type_col, net_type_col,
                                                          perc_fit_traces_col, average_trace_fitness_col,
                                                          log_fitness_col, pn_folder_col)], delimiter=';', fmt='%s')

def export_pnml(data: Data, path):
    for i in range(len(data.net_fitness_list)):
        current_path = f"{path}/pn_{i}"
        if not os.path.exists(current_path):
            os.makedirs(current_path)
        net_b, im_b, fm_b = data.net_fitness_list[i][0], data.net_fitness_list[i][1], data.net_fitness_list[i][2]
        net_u, im_u, fm_u = data.net_fitness_list[i][3], data.net_fitness_list[i][4], data.net_fitness_list[i][5]
        save_pnml_model(net_b, im_b, fm_b, f"{current_path}/pn_b.pnml")
        save_pnml_model(net_u, im_u, fm_u, f"{current_path}/pn_u.pnml")


def export_png(data: Data, path):
    for i in range(len(data.net_fitness_list)):
        current_path = f"{path}/pn_{i}"
        if not os.path.exists(current_path):
            os.makedirs(current_path)
        net_b, im_b, fm_b = data.net_fitness_list[i][0], data.net_fitness_list[i][1], data.net_fitness_list[i][2]
        net_u, im_u, fm_u = data.net_fitness_list[i][3], data.net_fitness_list[i][4], data.net_fitness_list[i][5]
        save_petri_net_image(net_b, im_b, fm_b, f"{current_path}/pn_b.png")
        save_petri_net_image(net_u, im_u, fm_u, f"{current_path}/pn_u.png")

def jbpt_basic_command(option=""):
    p = subprocess.run(f"{Data.framework} {option}", shell=True, capture_output=True, text=True)
    print(p.stdout)


