from flask import Flask,render_template,redirect,request,url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin,LoginManager,login_user,login_required,current_user
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///users.db"
db = SQLAlchemy()
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'Login' #nome da funçao da rota /login


# TABELA DO BANCO DE DADOS DOS USUARIOS#


class Usuario(db.Model, UserMixin):    
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(40), unique=True)
    senha = db.Column(db.String(150))
    tarefas = db.relationship('Tarefa', backref='dono')
    #   tipo = db.Column(db.String(20), default='usuario')



# TABELA DO BANCO DE DADOS DAS TAREFAS#

class Tarefa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
#RECEBE O FORMULARIO DO INDEX E INSERE NA TABELA 'USUARIO'

@app.route("/registro", methods=['POST','GET'])
def Registro():
    if request.method == 'POST':
        form_nome = request.form.get('nome')
        form_senha = request.form.get('senha')  

        buscar_nome = Usuario.query.filter_by(nome=form_nome).first()
        if buscar_nome is not None:
             
            flash('o nome ja existe')
            return redirect(url_for('Registro'))

        form2_senha = generate_password_hash(form_senha) # CRIO UM HASH PARA ESCONDER A SENHA PASSANDO O "FORM_SENHA"
        # A PARTIR DAQUI A SENHA VAI SER "ESCONDIDA"
        novo_usuario = Usuario(nome=form_nome, senha=form2_senha)
        db.session.add(novo_usuario)
        db.session.commit() 
        login_user(novo_usuario)

        return redirect(url_for('Todo',usuario_id=novo_usuario.id)) #<Usuario.id>#
    else:
        return render_template('registro.html')     

# AUTENTICAÇAO DE LOGIN

@app.route("/login", methods=['POST','GET'])
def Login():
    if request.method == 'POST':
        form_nome = request.form.get('nome')
        forma_senha = request.form.get('senha')
        Buscar_login = Usuario.query.filter_by(nome=form_nome).first()
        #PEGO AS INFORMAÇOES DO FORMULARIO E FILTRO PELO NOME
        
        if Buscar_login:
            if check_password_hash(Buscar_login.senha, forma_senha):
                login_user(Buscar_login)
                return redirect(url_for('Todo',usuario_id=Buscar_login.id))
            #SE O NOME E SENHA EXISTIREM, SERÁ VALIDADO E REDIRECIONADO AO TODO LIST PASSANDO O ID DO USUARIO
        else:
            flash('Usuario ou senha inválidos!')
            return redirect(url_for('Home'))
        
    else:
        flash('senha Incorreta!')
        return redirect(url_for('Home'))
        # SE NAO, AVISA QUE ESTA INCORRETA E VOLTA PARA O FORMULARIO DE LOGIN
    return redirect(url_for('Home'))

#ROTA LISTAGEM DE USUARIOS

@app.route ('/lista_usuarios')
@login_required
def Lista():
    # SE O USUARIO NAO SE CHAMAR ADMIN, SERÁ BARRADO AO ACESSAR ESSA ROTA
    if current_user.nome != 'admin':
        flash('voce deve ser um admin para acessar essa rota!')
        return redirect(url_for('Home'))
    #LISTA TODOS OS USUARIOS
    buscar_todos = Usuario.query.all()
    return render_template('lista_usuarios.html', usuario=buscar_todos)


@app.route ('/banir_usuario/<int:id>')
def Banir(id):
    buscar_usuario = Usuario.query.get(id)
    db.session.delete(buscar_usuario)
    db.session.commit()

    return redirect(url_for('Lista'))
        
# ROTA TODO LIST 

@app.route('/todo/<int:usuario_id>', methods=['POST', 'GET']) 
@login_required
def Todo(usuario_id):
    usuario_atual = Usuario.query.get(usuario_id)
    if not usuario_atual or usuario_atual.id != current_user.id:
        flash('acesso negado! logue para acessar a página!')
        return redirect(url_for('Home'))
    if request.method == 'POST':
        form_tarefa = request.form.get('tarefa')
        nova_tarefa = Tarefa(tarefa=form_tarefa, id_usuario=usuario_id,)
        db.session.add(nova_tarefa)
        db.session.commit()

    tarefa_atual = Tarefa.query.filter_by(id_usuario=usuario_id).all()
    return render_template('to-do-list.html',tarefa_html=tarefa_atual,usuario_html=usuario_atual)

#ROTA DELETAR

@app.route('/delete/<int:id>')
@login_required
def Deletar_tarefa(id):
        tarefa_para_deletar = Tarefa.query.get(id) # a variavel vai buscar e armazenar os dados que estao na tabela Tarefa baseado no id da coluna Tarefa (vai puxar tudo da tabela)

        if not tarefa_para_deletar or tarefa_para_deletar.id_usuario != current_user.id:    
            flash('voce nao tem permissao para acessar!')   
            return redirect(url_for('Home'))
        
        usuario_id_atual = tarefa_para_deletar.id_usuario #variavel responsavel por buscar uma tarefa específica no banco usando a chave primária id
        db.session.delete(tarefa_para_deletar)    
        db.session.commit()

        return redirect(url_for('Todo', usuario_id = usuario_id_atual)) #vai retornar a funçao todo, levando junto o id do usuario que foi armazenado em usuario_id_atual passando para (<int:usuario_id>)

# ROTA DE EDITAR TAREFA

@app.route('/editar/<int:id>', methods=["POST", "GET"])
@login_required
def Editar(id):

    buscar_tarefa = Tarefa.query.get(id)

    if not buscar_tarefa or buscar_tarefa.id_usuario != current_user.id:
        flash('voce nao pode acessar essa rota!')
        return redirect(url_for('Home'))


    if request.method == "POST":
        buscar_tarefa.tarefa = request.form.get ("tarefa")
        db.session.commit()
        id_dono = buscar_tarefa.id_usuario

        return redirect(url_for("Todo",usuario_id=id_dono ))

    return render_template("editar.html", editar_html=buscar_tarefa)
        
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)